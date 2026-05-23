import logging
import time
from typing import Dict, Any
from src.application.ports.document_analyzer import DocumentAnalyzerPort

logger = logging.getLogger("ai-ocr-service")

class ResilientDocumentAnalyzer(DocumentAnalyzerPort):
    """Décorateur qui exécute une stratégie principale et bascule sur le fallback en cas d'erreur.
    Implémente un pattern Circuit Breaker pour éviter le Thread Starvation."""
    
    def __init__(self, primary: DocumentAnalyzerPort, fallback: DocumentAnalyzerPort, max_failures: int = 3, reset_timeout: int = 300):
        self.primary = primary
        self.fallback = fallback
        self.max_failures = max_failures
        self.reset_timeout = reset_timeout
        self.failures = 0
        self.circuit_open_until = 0.0
        
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        current_time = time.time()
        
        # Si le circuit est ouvert, on va directement au fallback
        if current_time < self.circuit_open_until:
            logger.warning("⚡ Circuit ouvert (IA hors ligne). Basculement immédiat sur le fallback (Tesseract).")
            return await self.fallback.analyze(image_base64)
            
        try:
            result = await self.primary.analyze(image_base64)
            # Succès : on réinitialise le compteur d'erreurs
            if self.failures > 0:
                logger.info("✅ IA de nouveau opérationnelle. Fermeture du circuit.")
            self.failures = 0
            return result
        except Exception as e:
            self.failures += 1
            logger.warning(f"⚠️ Échec de l'analyseur primaire ({str(e)}). Échecs consécutifs: {self.failures}/{self.max_failures}")
            
            if self.failures >= self.max_failures:
                logger.error(f"🚨 IA en échec critique. Ouverture du circuit pour {self.reset_timeout} secondes.")
                self.circuit_open_until = current_time + self.reset_timeout
                
            return await self.fallback.analyze(image_base64)