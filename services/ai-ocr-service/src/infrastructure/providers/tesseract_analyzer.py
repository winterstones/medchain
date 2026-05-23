import asyncio
import base64
import io
import logging
from PIL import Image
import pytesseract
from typing import Dict, Any

from src.application.ports.document_analyzer import DocumentAnalyzerPort

logger = logging.getLogger("ai-ocr-service")

class TesseractAnalyzer(DocumentAnalyzerPort):
    """Stratégie de fallback utilisant Tesseract pour une OCR classique (sans LLM)."""
    
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        return await asyncio.to_thread(self._extract_sync, image_base64)
        
    def _extract_sync(self, image_base64: str) -> Dict[str, Any]:
        try:
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data))
            text = pytesseract.image_to_string(image, lang="fra")
            return {"raw_text": text.strip(), "medications": []}
        except Exception as e:
            logger.error(f"Erreur fatale du Fallback Tesseract: {e}")
            return {"raw_text": "Impossible d'extraire le texte du document.", "medications": []}