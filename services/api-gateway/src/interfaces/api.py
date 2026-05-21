from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Depends, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import aio_pika

from src.core.config import settings
from medchain_shared.utils.logger import setup_logger, correlation_id_ctx
from medchain_shared.utils.middlewares import CorrelationIdMiddleware

logger = setup_logger("api-gateway", settings.log_level)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Démarrage de l'API Gateway et connexion à RabbitMQ...")
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    app.state.amqp_channel = channel
    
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
app.add_middleware(CorrelationIdMiddleware)

async def get_amqp_channel(request: Request) -> aio_pika.abc.AbstractChannel:
    return request.app.state.amqp_channel

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "service": "api-gateway"}

import json
import uuid
import base64

@app.post("/api/v1/prescriptions/upload", status_code=202, tags=["Prescriptions"])
async def upload_prescription(file: UploadFile = File(...), channel: aio_pika.abc.AbstractChannel = Depends(get_amqp_channel)):
    logger.info(f"Réception du fichier {file.filename}")
    current_id = correlation_id_ctx.get()
    
    # 1. Lecture du fichier et encodage en Base64
    file_bytes = await file.read()
    file_base64 = base64.b64encode(file_bytes).decode("utf-8")
    
    payload = {
        "filename": file.filename,
        "content_type": file.content_type,
        "file_data": file_base64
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