import asyncio
import json
import uuid
import base64
import os
import fitz  # PyMuPDF
from contextlib import asynccontextmanager
from fastapi import FastAPI
import aio_pika

from src.core.config import settings
from medchain_shared.utils.logger import setup_logger, correlation_id_ctx
from medchain_shared.utils.middlewares import CorrelationIdMiddleware
from medchain_shared.utils.rabbitmq import setup_rabbitmq_queue
from src.application.ports.document_analyzer import DocumentAnalyzerPort

from src.infrastructure.providers.ollama_analyzer import OllamaAnalyzer
from src.infrastructure.providers.easyocr_analyzer import EasyOCRAnalyzer
from src.infrastructure.providers.smart_router_analyzer import SmartRouterAnalyzer
from src.infrastructure.providers.text_correction import extract_prescription_metadata, extract_prescription_metadata_async
import hashlib

logger = setup_logger("ai-ocr-service", settings.log_level)

MAX_PDF_SIZE_BYTES = 10 * 1024 * 1024  # Limite de 10 Mo pour éviter les OOM

# Initialisation de l'analyseur composite
def get_analyzer() -> DocumentAnalyzerPort:
    ollama = OllamaAnalyzer()
    easyocr = EasyOCRAnalyzer()
    return SmartRouterAnalyzer(primary=easyocr, fallback=ollama)

document_analyzer = get_analyzer()

def convert_pdf_to_base64_image(pdf_bytes: bytes) -> str:
    """Convertit la première page d'un PDF en image PNG encodée en Base64."""
    if len(pdf_bytes) > MAX_PDF_SIZE_BYTES:
        raise ValueError(f"Fichier PDF trop lourd. Max autorisé: {MAX_PDF_SIZE_BYTES / 1024 / 1024} Mo")
        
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
            
            # 1.5 Claim Check: Lecture depuis le volume partagé
            file_path = payload.get("file_path")
            if not file_path or not os.path.exists(file_path):
                raise FileNotFoundError(f"Fichier introuvable sur le volume partagé: {file_path}")
                
            def read_file_sync(path: str) -> bytes:
                with open(path, "rb") as f:
                    return f.read()
                    
            raw_bytes = await asyncio.to_thread(read_file_sync, file_path)
            
            if "pdf" in content_type.lower() or payload.get("filename", "").lower().endswith(".pdf"):
                logger.info("📄 Document PDF détecté. Conversion de la première page en image...")
                file_base64 = await asyncio.to_thread(convert_pdf_to_base64_image, raw_bytes)
            else:
                file_base64 = base64.b64encode(raw_bytes).decode("utf-8")
            
            # 2. Analyse du document via l'orchestrateur résilient
            logger.info("👁️ Début de l'analyse du document...")
            result = await document_analyzer.analyze(file_base64)
            
            medications = result.get("medications", [])
            extracted_text = result.get("raw_text", "Aucun texte détecté.")
            logger.info(f"✅ Analyse terminée. Médicaments trouvés: {medications}")

            metadata = await extract_prescription_metadata_async(extracted_text)
            
            # Hash déterministe (Idempotence)
            # Canonisation forte : lowercase, strip, tri
            canonical_meds = []
            import re
            for m in medications:
                raw_qty = str(m.get("quantity", "1"))
                qty_match = re.search(r'\d+', raw_qty)
                qty = int(qty_match.group()) if qty_match else 1
                
                canonical_meds.append({
                    "molecule": m.get("molecule", "").lower().strip(),
                    "dosage": str(m.get("dosage", "N/A")).lower().strip(),
                    "quantity": qty
                })
            canonical_meds.sort(key=lambda x: x["molecule"])
                
            hash_input = {
                "medications": canonical_meds,
                "doctor": metadata.get("doctor", "").lower().strip(),
                "patient": metadata.get("patient", "").lower().strip(),
                "date": metadata.get("date", "").strip()
            }
            content_hash = hashlib.sha256(json.dumps(hash_input, sort_keys=True).encode("utf-8")).hexdigest()
            
            # Short ID (ex: MC-A7F3B2)
            import random
            import string
            short_id = "MC-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

            scanned_payload = {
                "prescription_id": short_id,
                "content_hash": content_hash,
                "raw_text": extracted_text,
                "medications": medications,
                "metadata": metadata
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
        finally:
            # Nettoyage : Suppression du fichier physique (Claim Check Pattern)
            try:
                payload = json.loads(message.body.decode())
                file_path = payload.get("file_path")
                if file_path and os.path.exists(file_path):
                    os.remove(file_path)
                    logger.info(f"🧹 Fichier nettoyé du volume partagé : {file_path}")
            except Exception as e:
                logger.warning(f"⚠️ Impossible de supprimer le fichier {payload.get('file_path', 'inconnu')}: {e}")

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