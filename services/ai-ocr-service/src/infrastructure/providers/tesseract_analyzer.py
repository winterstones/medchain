import asyncio
import base64
import io
import logging
from PIL import Image
import pytesseract
from typing import Dict, Any

from src.application.ports.document_analyzer import DocumentAnalyzerPort
from src.infrastructure.providers.image_preprocessing import enhance_image_for_ocr
from src.infrastructure.providers.text_correction import extract_medications_from_text

logger = logging.getLogger("ai-ocr-service")

class TesseractAnalyzer(DocumentAnalyzerPort):
    """Stratégie de fallback utilisant Tesseract pour une OCR classique (sans LLM)."""
    
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        return await asyncio.to_thread(self._extract_sync, image_base64)
        
    def _extract_sync(self, image_base64: str) -> Dict[str, Any]:
        try:
            image_data = base64.b64decode(image_base64)
            # Preprocessing via OpenCV
            enhanced_data = enhance_image_for_ocr(image_data)
            
            image = Image.open(io.BytesIO(enhanced_data))
            # psm 3 = Fully automatic page segmentation (better for prescriptions with logos + text)
            text = pytesseract.image_to_string(image, lang="fra+eng", config="--oem 3 --psm 3")
            
            logger.info(f"Tesseract raw text:\n{text}")
            
            # Postprocessing via Rapidfuzz
            medications = extract_medications_from_text(text)
            
            return {"raw_text": text.strip(), "medications": medications}
        except Exception as e:
            logger.error(f"Erreur fatale du Fallback Tesseract: {e}")
            return {"raw_text": "Impossible d'extraire le texte du document.", "medications": []}