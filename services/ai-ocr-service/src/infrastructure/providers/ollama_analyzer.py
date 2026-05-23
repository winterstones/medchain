import json
import httpx
import logging
from typing import Dict, Any

from src.application.ports.document_analyzer import DocumentAnalyzerPort
from src.core.config import settings
from src.infrastructure.providers.text_correction import correct_medication_name

logger = logging.getLogger("ai-ocr-service")

class OllamaAnalyzer(DocumentAnalyzerPort):
    """Stratégie d'analyse multimodale utilisant un LLM Vision local via Ollama."""
    
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        prompt = """
        Tu es un expert médical spécialisé dans la transcription stricte d'ordonnances. Lis attentivement cette ordonnance.
        L'ordonnance peut être entièrement manuscrite, tapée à l'ordinateur (texte imprimé), ou un mélange des deux.
        RÈGLE ABSOLUE : Tu dois transcrire EXACTEMENT ce qui est écrit. N'invente AUCUN nom, AUCUNE date, AUCUN texte qui n'est pas explicitement visible sur l'image. Si l'image est illisible, laisse le texte vide.
        Extrais le texte brut, ainsi que la liste des médicaments prescrits.
        Réponds UNIQUEMENT avec un objet JSON valide ayant la structure suivante :
        {
            "raw_text": "Le texte complet lu sur l'ordonnance...",
            "medications": [
                {"molecule": "Nom du médicament", "quantity": entier}
            ]
        }
        Si aucun médicament n'est clairement identifiable, renvoie un tableau vide pour "medications".
        Si la quantité n'est pas spécifiée, utilise 1.
        """
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.llm_provider_url}/api/generate",
                json={
                    "model": settings.llm_model_name,
                    "prompt": prompt,
                    "images": [image_base64],
                    "format": "json",
                    "stream": False,
                    "options": {"num_ctx": 1024}
                },
                timeout=120.0
            )
            response.raise_for_status()
            
            raw_response = response.json().get("response", "").strip()
            cleaned = raw_response.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                
            try:
                data = json.loads(cleaned)
                
                # --- Guardrail: Correction des noms via RapidFuzz ---
                if "medications" in data and isinstance(data["medications"], list):
                    for med in data["medications"]:
                        if "molecule" in med:
                            med["molecule"] = correct_medication_name(med["molecule"])
                
                return data
            except json.JSONDecodeError as e:
                logger.error(f"Le LLM a retourné un JSON invalide: {str(e)}")
                raise ValueError("LLM JSON Generation Failed")