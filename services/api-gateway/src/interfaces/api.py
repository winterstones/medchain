from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends, UploadFile, File, WebSocket, WebSocketDisconnect, Security, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
import aio_pika
import asyncio
import json
import uuid
import base64
import os
import httpx
import time
import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization

from src.core.config import settings
from medchain_shared.utils.logger import setup_logger, correlation_id_ctx
from medchain_shared.utils.rabbitmq import setup_rabbitmq_queue
from medchain_shared.crypto.jwt import verify_decentralized_jwt, DecentralizedJWTError

logger = setup_logger("api-gateway", settings.log_level)

# --- Sécurité Décentralisée ---
security = HTTPBearer()

def get_current_user_pubkey(credentials: HTTPAuthorizationCredentials = Security(security)) -> str:
    try:
        payload = verify_decentralized_jwt(credentials.credentials)
        # On suppose que 'sub' contient l'adresse ou la clé publique de l'utilisateur
        return payload.get("sub", "Unknown")
    except DecentralizedJWTError as e:
        raise HTTPException(
            status_code=403,
            detail=str(e)
        )

# --- Gestionnaire de WebSockets ---
class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, correlation_id: str):
        await websocket.accept()
        self.active_connections[correlation_id] = websocket

    def disconnect(self, correlation_id: str):
        if correlation_id in self.active_connections:
            del self.active_connections[correlation_id]

    async def send_message(self, message: dict, correlation_id: str):
        if correlation_id in self.active_connections:
            await self.active_connections[correlation_id].send_json(message)

manager = ConnectionManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Démarrage de l'API Gateway et connexion à RabbitMQ...")
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    app.state.amqp_channel = channel

    # Consommateur RabbitMQ global pour les WebSockets
    async def websocket_message_consumer(message: aio_pika.abc.AbstractIncomingMessage):
        async with message.process():
            correlation_id = message.correlation_id
            # Si un utilisateur a une page ouverte avec ce correlation_id
            if correlation_id and correlation_id in manager.active_connections:
                try:
                    payload = json.loads(message.body.decode("utf-8"))
                    payload["event"] = message.routing_key  # Informe React de l'étape en cours
                    await manager.send_message(payload, correlation_id)
                except Exception as e:
                    logger.error(f"Erreur de dispatch WebSocket: {e}")

    queue = await setup_rabbitmq_queue(
        channel=channel,
        queue_name="queue.apigateway.websockets",
        routing_keys=["prescription.scanned.*", "utxo.token.*"]
    )
    await queue.consume(websocket_message_consumer)
    
    yield  # Application tourne ici
    
    logger.info("Fermeture de la connexion RabbitMQ...")
    await connection.close()

app = FastAPI(title="MedChain API Gateway", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Correlation-ID"]
)

# Middleware sécurisé : s'applique uniquement au HTTP (laisse passer les WebSockets)
@app.middleware("http")
async def safe_correlation_id_middleware(request: Request, call_next):
    corr_id = request.headers.get("X-Correlation-ID") or str(uuid.uuid4())
    correlation_id_ctx.set(corr_id)
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = corr_id
    return response

async def get_amqp_channel(request: Request) -> aio_pika.abc.AbstractChannel:
    return request.app.state.amqp_channel

@app.get("/api/v1/network", tags=["Blockchain"])
async def reverse_proxy_network_status():
    """Reverse proxy vers un nœud pour obtenir l'état du réseau"""
    node_url = get_blockchain_url()
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{node_url}/api/v1/network", timeout=5.0)
            if resp.status_code == 200:
                return resp.json()
            return {"error": "Node not ready"}
        except httpx.RequestError as e:
            logger.error(f"Erreur de communication avec le blockchain node: {e}")
            return {"error": "Nodes unavailable"}

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "service": "api-gateway"}

@app.get("/api/v1/auth/mock-token", tags=["Auth"])
async def get_mock_token():
    """Fournit un token JWT simulé et valide pour l'interface de démonstration."""
    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()
    
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    ).decode('utf-8')
    
    pub_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode('utf-8')
    
    payload = {
        "sub": "demo_doctor_wallet_address",
        "pub_key": pub_pem,
        "exp": int(time.time()) + 3600
    }
    
    token = jwt.encode(payload, priv_pem, algorithm="ES256")
    return {"access_token": token, "token_type": "bearer"}

@app.websocket("/ws/status/{correlation_id}")
async def websocket_endpoint(websocket: WebSocket, correlation_id: str):
    await manager.connect(websocket, correlation_id)
    try:
        while True:
            await websocket.receive_text()  # Garde la connexion ouverte
    except WebSocketDisconnect:
        manager.disconnect(correlation_id)

@app.post("/api/v1/prescriptions/upload", status_code=202, tags=["Prescriptions"])
async def upload_prescription(
    file: UploadFile = File(...), 
    channel: aio_pika.abc.AbstractChannel = Depends(get_amqp_channel),
    user_pubkey: str = Depends(get_current_user_pubkey)
):
    logger.info(f"Réception du fichier {file.filename} par l'utilisateur {user_pubkey}")
    
    # Contournement de l'isolation des ContextVars dans FastAPI
    current_id = correlation_id_ctx.get()
    if not current_id:
        current_id = str(uuid.uuid4())
        correlation_id_ctx.set(current_id)
    
    # 1. Lecture du fichier et sauvegarde sur le volume partagé (Claim Check Pattern)
    file_bytes = await file.read()
    
    # On crée le dossier s'il n'existe pas
    shared_dir = "/shared_payloads"
    os.makedirs(shared_dir, exist_ok=True)
    
    # On sauvegarde le fichier
    file_ext = file.filename.split(".")[-1] if "." in file.filename else "bin"
    file_path = os.path.join(shared_dir, f"{current_id}.{file_ext}")
    
    def save_file_sync(data: bytes, path: str):
        with open(path, "wb") as f:
            f.write(data)
            
    await asyncio.to_thread(save_file_sync, file_bytes, file_path)
    
    # Le payload est désormais ultra-léger
    payload = {
        "filename": file.filename,
        "content_type": file.content_type,
        "file_path": file_path
    }
    
    # 2. Déclaration de l'exchange Topic
    exchange = await channel.declare_exchange(
        "medchain.topic.exchange",
        aio_pika.ExchangeType.TOPIC,
        durable=True
    )
    
    # 3. Publication du message dans RabbitMQ
    message = aio_pika.Message(
        body=json.dumps(payload).encode(),
        correlation_id=current_id
    )
    await exchange.publish(message, routing_key="prescription.uploaded.raw")
    
    logger.info(f"Fichier {file.filename} publié sur RabbitMQ (Routing Key: prescription.uploaded.raw)")
    return {"status": "pending", "correlation_id": current_id, "message": "Fichier accepté. Analyse en cours..."}

@app.post("/api/v1/prescriptions/mock-mint", status_code=202, tags=["Prescriptions"])
async def mock_mint_prescription(channel: aio_pika.abc.AbstractChannel = Depends(get_amqp_channel)):
    """Mock endpoint to test the UTXO generation flow for a presentation."""
    prescription_id = str(uuid.uuid4())
    mock_payload = {
        "prescription_id": prescription_id,
        "medications": [
            {"molecule": "Paracetamol", "quantity": 3},
            {"molecule": "Ibuprofen", "quantity": 1}
        ]
    }
    
    # Publication du message dans l'exchange topic
    exchange = await channel.declare_exchange(
        "medchain.topic.exchange",
        aio_pika.ExchangeType.TOPIC,
        durable=True
    )
    
    message = aio_pika.Message(
        body=json.dumps(mock_payload).encode(),
        correlation_id=correlation_id_ctx.get()
    )
    
    await exchange.publish(
        message,
        routing_key="prescription.scanned.success"
    )
    
    logger.info(f"Mock event published for prescription_id: {prescription_id}")
    return {"status": "minting_started", "prescription_id": prescription_id, "medications": mock_payload["medications"]}

# --- Reverse Proxy vers le Blockchain Engine ---

import random
BLOCKCHAIN_NODES = [
    "http://blockchain-node-1:8000",
    "http://blockchain-node-2:8000",
    "http://blockchain-node-3:8000"
]
def get_blockchain_url():
    return random.choice(BLOCKCHAIN_NODES)

@app.get("/api/v1/utxos/{prescription_id}", tags=["Blockchain Proxy"])
async def proxy_get_utxos(prescription_id: str):
    """
    Relais vers le moteur blockchain pour récupérer les UTXOs.
    """
    node_url = get_blockchain_url()
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{node_url}/api/v1/utxos/{prescription_id}", timeout=10.0)
            if resp.status_code != 200:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            return resp.json()
        except httpx.RequestError as e:
            logger.error(f"Erreur de communication avec le blockchain-engine: {e}")
            raise HTTPException(status_code=503, detail="Blockchain engine indisponible")

@app.get("/api/v1/stats", tags=["Blockchain Proxy"])
async def proxy_get_stats():
    """
    Relais vers le moteur blockchain pour récupérer les statistiques.
    """
    node_url = get_blockchain_url()
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{node_url}/api/v1/stats", timeout=5.0)
            if resp.status_code != 200:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            return resp.json()
        except httpx.RequestError as e:
            logger.error(f"Erreur de communication avec le blockchain-engine: {e}")
            raise HTTPException(status_code=503, detail="Blockchain engine indisponible")

@app.get("/api/v1/blocks", tags=["Blockchain Proxy"])
async def proxy_get_blocks(limit: int = 20, offset: int = 0):
    """
    Relais vers le moteur blockchain pour récupérer les blocs.
    """
    node_url = get_blockchain_url()
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{node_url}/api/v1/blocks?limit={limit}&offset={offset}", timeout=5.0)
            if resp.status_code != 200:
                raise HTTPException(status_code=resp.status_code, detail=resp.text)
            return resp.json()
        except httpx.RequestError as e:
            logger.error(f"Erreur de communication avec le blockchain-engine: {e}")
            raise HTTPException(status_code=503, detail="Blockchain engine indisponible")

@app.post("/api/v1/utxos/spend", tags=["Blockchain Proxy"])
async def proxy_spend_utxos(request: Request):
    """
    Relais vers le moteur blockchain pour dépenser les UTXOs.
    """
    payload = await request.json()
    node_url = get_blockchain_url()
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{node_url}/api/v1/utxos/spend", json=payload, timeout=10.0)
            if resp.status_code != 200:
                # Si erreur (ex: Double Spend), on renvoie l'erreur originale
                try:
                    detail = resp.json().get("detail", resp.text)
                except:
                    detail = resp.text
                raise HTTPException(status_code=resp.status_code, detail=detail)
            return resp.json()
        except httpx.RequestError as e:
            logger.error(f"Erreur de communication avec le blockchain-engine: {e}")
            raise HTTPException(status_code=503, detail="Blockchain engine indisponible")