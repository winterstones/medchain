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
            medications = body.get("medications", [])
            
            if not prescription_id or not medications:
                logger.error("Payload invalide reçu.")
                await message.nack(requeue=False)
                return

            utxos, merkle_root = await mint_use_case.execute(prescription_id, medications)
            logger.info(f"Minting terminé avec succès. UTXOs générés: {len(utxos)}, Merkle Root: {merkle_root}")
            
            # Publication de l'événement final pour le WebSocket
            exchange = await channel.get_exchange("medchain.topic.exchange")
            response_payload = {
                "prescription_id": prescription_id,
                "merkle_root": merkle_root,
                "utxos_count": len(utxos),
                "status": "completed"
            }
            
            response_message = aio_pika.Message(
                body=json.dumps(response_payload).encode(),
                correlation_id=correlation_id
            )
            await exchange.publish(response_message, routing_key="utxo.token.issued")
            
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
    
    yield
    
    logger.info("Fermeture de la connexion RabbitMQ...")
    await connection.close()

app = FastAPI(title="MedChain Blockchain Engine", lifespan=lifespan)
app.add_middleware(CorrelationIdMiddleware)

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "service": "blockchain-engine"}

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