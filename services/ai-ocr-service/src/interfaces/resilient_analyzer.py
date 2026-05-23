import logging
from typing import Dict, Any
from src.application.ports.document_analyzer import DocumentAnalyzerPort

logger = logging.getLogger("ai-ocr-service")

class ResilientDocumentAnalyzer(DocumentAnalyzerPort):
    """Décorateur qui exécute une stratégie principale et bascule sur le fallback en cas d'erreur."""
    
    def __init__(self, primary: DocumentAnalyzerPort, fallback: DocumentAnalyzerPort):
        self.primary = primary
        self.fallback = fallback
        
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        try:
            return await self.primary.analyze(image_base64)
        except Exception as e:
            logger.warning(f"⚠️ Échec de l'analyseur primaire ({str(e)}). Basculement sur le fallback...")
            return await self.fallback.analyze(image_base64)