import io
import logging
from typing import Dict, Any
import numpy as np
from PIL import Image

from src.application.ports.document_analyzer import DocumentAnalyzerPort
from src.infrastructure.providers.text_correction import extract_medications_from_text

# On importe easyocr en lazy loading pour ne pas ralentir le démarrage si non utilisé
try:
    import easyocr
    reader = easyocr.Reader(['fr', 'en'], gpu=False, model_storage_directory='/app/.EasyOCR', user_network_directory='/app/.EasyOCR/user_network')
except ImportError:
    reader = None

logger = logging.getLogger("ai-ocr-service")

class EasyOCRAnalyzer(DocumentAnalyzerPort):
    """Stratégie d'analyse utilisant EasyOCR (Meilleur pour le texte manuscrit)."""
    
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        import base64
        
        logger.info("Analyse via EasyOCR (modèles Deep Learning dédiés au texte manuscrit)...")
        if reader is None:
            raise RuntimeError("EasyOCR n'est pas installé ou n'a pas pu être initialisé.")
            
        try:
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data)).convert('RGB')
            image_np = np.array(image)
            
            # detail=0 renvoie juste une liste de chaînes de caractères (le texte)
            results = reader.readtext(image_np, detail=0)
            text = "\n".join(results)
            
            logger.info(f"EasyOCR raw text:\n{text}")
            
            # Postprocessing via Rapidfuzz
            medications = extract_medications_from_text(text, score_cutoff=70)
            
            return {
                "raw_text": text,
                "medications": medications
            }
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse EasyOCR: {str(e)}")
            raise ValueError(f"EasyOCR processing failed: {str(e)}")
