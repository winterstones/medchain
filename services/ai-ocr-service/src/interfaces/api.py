import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
import aio_pika

from src.core.config import settings
from medchain_shared.utils.logger import setup_logger
from medchain_shared.utils.middlewares import CorrelationIdMiddleware
from medchain_shared.utils.rabbitmq import setup_rabbitmq_queue

logger = setup_logger("ai-ocr-service", settings.log_level)

async def on_message_received(message: aio_pika.abc.AbstractIncomingMessage):
    async with message.process(ignore_processed=True):
        try:
            logger.info("Image reçue pour extraction OCR/IA")
            # Logique OCR + Ollama à venir...
            await message.ack()
        except Exception:
            logger.error("Échec de l'extraction. Envoi vers DLQ.", exc_info=True)
            await message.nack(requeue=False)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Démarrage du AI-OCR Service et connexion à RabbitMQ...")
    connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await connection.channel()
    app.state.amqp_channel = channel

    queue = await setup_rabbitmq_queue(
        channel=channel,
        queue_name="queue.ai_ocr.process",
        routing_keys=["prescription.upload.pending"]
    )
    task = asyncio.create_task(queue.consume(on_message_received))
    
    yield
    
    logger.info("Fermeture de la connexion RabbitMQ...")
    task.cancel()
    await connection.close()

app = FastAPI(title="MedChain AI & OCR Service", lifespan=lifespan)
app.add_middleware(CorrelationIdMiddleware)

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "service": "ai-ocr-service"}