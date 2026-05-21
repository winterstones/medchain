import asyncio
import json
import uuid
import base64
import fitz  # PyMuPDF
from contextlib import asynccontextmanager
from fastapi import FastAPI
import aio_pika
import httpx

from src.core.config import settings
from medchain_shared.utils.logger import setup_logger, correlation_id_ctx
from medchain_shared.utils.middlewares import CorrelationIdMiddleware
from medchain_shared.utils.rabbitmq import setup_rabbitmq_queue

logger = setup_logger("ai-ocr-service", settings.log_level)

async def extract_medications_with_vlm(image_base64: str) -> dict:
    """Appelle l'API Ollama locale avec un modèle Vision pour analyser l'image directement."""
    prompt = f"""
    Tu es un expert médical. Lis attentivement cette ordonnance médicale fournie en image.
    L'ordonnance peut être entièrement manuscrite, tapée à l'ordinateur (texte imprimé), ou un mélange des deux.
    Extrais le texte brut que tu arrives à lire, ainsi que la liste des médicaments prescrits.
    Réponds UNIQUEMENT avec un objet JSON valide ayant la structure suivante :
    {{
        "raw_text": "Le texte complet lu sur l'ordonnance...",
        "medications": [
            {{"molecule": "Nom du médicament", "quantity": entier}}
        ]
    }}
    Si aucun médicament n'est clairement identifiable, renvoie un tableau vide pour "medications".
    Si la quantité n'est pas spécifiée, utilise 1.
    """
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.llm_provider_url}/api/generate",
            json={
                "model": settings.llm_model_name,
                "prompt": prompt,
                "images": [image_base64],  # Ollama prend directement l'image
                "format": "json",  # Force Ollama à générer du JSON strict
                "stream": False
            },
            timeout=180.0  # L'inférence visuelle prend un peu plus de temps
        )
        response.raise_for_status()
        data = response.json()
        result = json.loads(data["response"])
        return result

def convert_pdf_to_base64_image(pdf_bytes: bytes) -> str:
    """Convertit la première page d'un PDF en image PNG encodée en Base64."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    page = doc.load_page(0)
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # Zoom 2x pour une meilleure qualité de lecture IA
    img_bytes = pix.tobytes("png")
    return base64.b64encode(img_bytes).decode("utf-8")

async def on_message_received(message: aio_pika.abc.AbstractIncomingMessage, channel: aio_pika.abc.AbstractChannel):
    async with message.process(ignore_processed=True):
        try:
            correlation_id = message.correlation_id
            if correlation_id:
                correlation_id_ctx.set(correlation_id)
                
            logger.info(f"📥 Réception d'une nouvelle ordonnance à analyser (Correlation ID: {correlation_id})")
            
            # 1. Décodage du message et de l'image
            payload = json.loads(message.body.decode())
            content_type = payload.get("content_type", "")
            
            # 1.5 Vérification si c'est un PDF
            if "pdf" in content_type.lower() or payload.get("filename", "").lower().endswith(".pdf"):
                logger.info("📄 Document PDF détecté. Conversion de la première page en image...")
                pdf_bytes = base64.b64decode(payload["file_data"])
                file_base64 = await asyncio.to_thread(convert_pdf_to_base64_image, pdf_bytes)
            else:
                file_base64 = payload["file_data"]
            
            # 2. Analyse Multimodale (Vision LLM)
            logger.info(f"👁️ Début de l'analyse multimodale avec {settings.llm_model_name}...")
            try:
                result = await extract_medications_with_vlm(file_base64)
                medications = result.get("medications", [])
                extracted_text = result.get("raw_text", "Aucun texte détecté sur l'image.")
                logger.info(f"✅ Analyse IA terminée. Médicaments trouvés: {medications}")
            except Exception as e:
                logger.error(f"Erreur lors de l'appel à Ollama: {e}")
                medications = [] # Fallback de sécurité
                extracted_text = "Erreur lors de l'analyse visuelle par le modèle."

            scanned_payload = {
                "prescription_id": str(uuid.uuid4()),
                "raw_text": extracted_text,
                "medications": medications
            }

            # 4. Publication du résultat vers le Moteur Blockchain
            exchange = await channel.get_exchange("medchain.topic.exchange")
            response_message = aio_pika.Message(
                body=json.dumps(scanned_payload).encode(),
                correlation_id=correlation_id
            )
            await exchange.publish(response_message, routing_key="prescription.scanned.success")
            logger.info("📤 Données structurées envoyées à la blockchain (Routing Key: prescription.scanned.success)")

            await message.ack()
        except Exception as e:
            logger.error(f"❌ Erreur critique lors de l'OCR : {str(e)}", exc_info=True)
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
        routing_keys=["prescription.uploaded.raw"]
    )
    
    async def process_message(msg: aio_pika.abc.AbstractIncomingMessage):
        await on_message_received(msg, channel)
        
    # Enregistrement "bloquant" pour s'assurer que RabbitMQ nous écoute bien
    await queue.consume(process_message)
    
    yield
    
    logger.info("Fermeture de la connexion RabbitMQ...")
    await connection.close()

app = FastAPI(title="MedChain AI & OCR Service", lifespan=lifespan)
app.add_middleware(CorrelationIdMiddleware)

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "service": "ai-ocr-service"}