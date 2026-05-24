import asyncio
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import aio_pika

from src.core.config import settings
from medchain_shared.utils.logger import setup_logger, correlation_id_ctx
from medchain_shared.utils.middlewares import CorrelationIdMiddleware
from medchain_shared.utils.rabbitmq import setup_rabbitmq_queue

from src.infrastructure.repositories.sqlite_utxo_repository import SQLiteUTXORepository
from src.application.use_cases.mint_utxos import MintUTXOsUseCase
from src.application.use_cases.get_utxos import GetUTXOsUseCase
from src.application.use_cases.spend_utxos import SpendUTXOsUseCase, DoubleSpendError, UTXONotFoundError
from src.infrastructure.p2p.node import p2p_node
from src.core.miner import Miner
import os

logger = setup_logger("blockchain-engine", settings.log_level)

utxo_repo = SQLiteUTXORepository()
mint_use_case = MintUTXOsUseCase(utxo_repository=utxo_repo)
get_utxos_use_case = GetUTXOsUseCase(utxo_repository=utxo_repo)
spend_utxos_use_case = SpendUTXOsUseCase(utxo_repository=utxo_repo)

class SpendRequest(BaseModel):
    utxo_ids: List[str]

async def on_message_received(message: aio_pika.abc.AbstractIncomingMessage, channel: aio_pika.abc.AbstractChannel):
    async with message.process(ignore_processed=True):
        try:
            correlation_id = message.correlation_id
            if correlation_id:
                correlation_id_ctx.set(correlation_id)
                
            logger.info(f"🔗 Événement reçu dans blockchain-engine (Correlation ID: {correlation_id})")
            body = json.loads(message.body.decode('utf-8'))
            prescription_id = body.get("prescription_id")
            content_hash = body.get("content_hash")
            medications = body.get("medications", [])
            
            if not prescription_id or not medications or not content_hash:
                logger.error("Payload invalide reçu.")
                await message.nack(requeue=False)
                return

            # On met le correlation ID dans le use case pour le passer à la transaction
            mint_use_case.current_correlation_id = correlation_id
            
            utxos, merkle_root = await mint_use_case.execute(prescription_id, content_hash, medications)
            logger.info(f"Transaction MINT envoyée au Mempool. En attente de minage...")
            
            await message.ack()
        except Exception as e:
            logger.error(f"Erreur critique. Envoi vers DLQ. {str(e)}", exc_info=True)
            await message.nack(requeue=False)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Démarrage du Blockchain Engine, setup SQLite et connexion à RabbitMQ...")
    await utxo_repo.setup()
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    app.state.amqp_channel = channel

    # Configuration de la queue et abonnement
    queue = await setup_rabbitmq_queue(
        channel=channel,
        queue_name="queue.blockchain.minting",
        routing_keys=["prescription.scanned.success"]
    )
    
    async def process_message(msg: aio_pika.abc.AbstractIncomingMessage):
        await on_message_received(msg, channel)
        
    await queue.consume(process_message)
    
    # Démarrage du P2P Node et du Mineur
    await p2p_node.start()
    app.state.miner = Miner(repository=utxo_repo, difficulty=3)
    await app.state.miner.start()
    
    yield
    
    logger.info("Fermeture de la connexion RabbitMQ et arrêt du mineur...")
    app.state.miner.stop()
    await connection.close()

app = FastAPI(title="MedChain Blockchain Engine", lifespan=lifespan)
app.add_middleware(CorrelationIdMiddleware)

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "service": "blockchain-engine", "node_id": os.environ.get("HOSTNAME", "unknown")}

@app.get("/api/v1/network", tags=["Blockchain"])
async def get_network_status():
    """Récupère l'état du réseau P2P et du Nœud."""
    latest_block = await utxo_repo.get_latest_block_index()
    return {
        "node_id": os.environ.get("HOSTNAME", "unknown-node"),
        "role": "Miner / Validator Node",
        "protocol": "Proof of Work",
        "difficulty": 3,
        "chain_height": latest_block
    }

@app.get("/api/v1/stats", tags=["Blockchain"])
async def get_blockchain_stats():
    """Récupère les statistiques de la blockchain pour le dashboard."""
    stats = await utxo_repo.get_stats()
    return stats

@app.get("/api/v1/blocks", tags=["Blockchain"])
async def get_recent_blocks(limit: int = 20, offset: int = 0):
    """Récupère la liste des derniers blocs."""
    blocks = await utxo_repo.get_recent_blocks(limit=limit, offset=offset)
    return {"blocks": blocks}

@app.get("/api/v1/utxos/{prescription_id}", tags=["Blockchain"])
async def get_prescription_utxos(prescription_id: str):
    """
    Récupère tous les UTXOs liés à une ordonnance.
    Le pharmacien a besoin de récupérer le nonce et molecule_hash pour valider la délivrance.
    """
    utxos = await get_utxos_use_case.execute(prescription_id)
    return {"prescription_id": prescription_id, "utxos": utxos}

@app.post("/api/v1/utxos/spend", tags=["Blockchain"])
async def spend_utxos(payload: SpendRequest):
    """
    Tente de "dépenser" un ou plusieurs UTXOs lors d'une délivrance en pharmacie.
    Applique la protection Anti-Double Dépense.
    """
    try:
        rows_updated = await spend_utxos_use_case.execute(payload.utxo_ids)
        return {"status": "success", "message": f"{rows_updated} UTXOs brûlés avec succès"}
    except DoubleSpendError as e:
        logger.warning(f"Double-Spend évité: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except UTXONotFoundError as e:
        logger.warning(f"UTXO introuvable: {e}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Erreur serveur lors du spend: {e}")
        raise HTTPException(status_code=500, detail="Erreur interne de la blockchain")