import logging
from typing import Dict, Any

from src.application.ports.document_analyzer import DocumentAnalyzerPort

logger = logging.getLogger("ai-ocr-service")

class SmartRouterAnalyzer(DocumentAnalyzerPort):
    """Routeur intelligent qui exécute Tesseract (OCR) en premier pour la rapidité.
    Si l'OCR échoue à extraire du sens (texte court ou aucun médicament détecté),
    il route l'image vers l'IA de vision (Ollama) conçue pour le manuscrit."""
    
    def __init__(self, primary: DocumentAnalyzerPort, fallback: DocumentAnalyzerPort):
        # primary = TesseractAnalyzer
        # fallback = OllamaAnalyzer
        self.primary = primary
        self.fallback = fallback
        
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        logger.info("Tentative de lecture ultra-rapide via OCR (Tesseract)...")
        try:
            result = await self.primary.analyze(image_base64)
            
            raw_text = result.get("raw_text", "")
            medications = result.get("medications", [])
            
            # Heuristique d'échec de l'OCR
            # Si le texte est très court (< 50) ou qu'on ne trouve aucun médicament,
            # on suppose que c'est une ordonnance manuscrite illisible par l'OCR.
            if len(raw_text) < 50 or len(medications) == 0:
                logger.warning("⚠️ OCR illisible ou incomplet (vraisemblablement manuscrit). Basculement sur l'IA Vision (Ollama).")
                return await self.fallback.analyze(image_base64)
                
            logger.info("✅ OCR réussie. Ordonnance tapée à l'ordinateur détectée.")
            return result
            
        except Exception as e:
            logger.warning(f"⚠️ Erreur critique du moteur primaire ({str(e)}). Basculement sur l'IA Vision (Ollama).")
            return await self.fallback.analyze(image_base64)
