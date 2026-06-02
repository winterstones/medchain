import json
import httpx
import logging
from typing import Dict, Any

from src.application.ports.document_analyzer import DocumentAnalyzerPort
from src.core.config import settings
from src.infrastructure.providers.text_correction import correct_medication_name, extract_medications_from_text

logger = logging.getLogger("ai-ocr-service")

class OllamaAnalyzer(DocumentAnalyzerPort):
    """Stratégie d'analyse multimodale utilisant un LLM Vision local via Ollama."""
    
    async def analyze(self, image_base64: str) -> Dict[str, Any]:
        prompt = """
        You are a medical expert transcribing prescriptions.
        Extract all text visible in the image exactly as written.
        Return ONLY a valid JSON object with the following structure:
        {
            "raw_text": "<all extracted text here>",
            "medications": [
                {
                    "molecule": "<actual name of the drug found>", 
                    "dosage": "<e.g., '500mg', '1g', or 'N/A' if not specified>",
                    "quantity": "<e.g., '1 boîte', '30 comprimés', '1', or 'N/A' if not specified>"
                }
            ]
        }
        CRITICAL: Do NOT output placeholder text like "Nom du médicament". Output the actual drug names you see (e.g., "Ibuprofen", "Paracetamol").
        If you cannot find any drugs, return an empty list [] for "medications".
        """
        
        timeout = httpx.Timeout(600.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{settings.llm_provider_url}/api/generate",
                json={
                    "model": settings.llm_model_name,
                    "prompt": prompt,
                    "images": [image_base64],
                    "format": "json",
                    "stream": False,
                    "options": {"num_ctx": 1024}
                }
            )
            response.raise_for_status()
            
            raw_response = response.json().get("response", "").strip()
            cleaned = raw_response.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                
            try:
                data = json.loads(cleaned)
                
                # --- Guardrail: Correction des noms via RapidFuzz ---
                medications = data.get("medications", [])
                valid_meds = []
                
                if isinstance(medications, list):
                    for med in medications:
                        if "molecule" in med:
                            # Ignorer les placeholders
                            if "name of the drug" in med["molecule"].lower() or "nom du" in med["molecule"].lower():
                                continue
                            med["molecule"] = correct_medication_name(med["molecule"])
                            valid_meds.append(med)
                
                # --- Guardrail 2: Si le LLM n'a pas su structurer le JSON, on cherche dans le texte brut ---
                if not valid_meds and "raw_text" in data:
                    logger.info("L'IA n'a pas structuré les médicaments. Extraction de secours depuis le texte brut...")
                    valid_meds = extract_medications_from_text(data["raw_text"], score_cutoff=75)
                
                logger.info(f"🧠 Texte brut extrait par l'IA: {data.get('raw_text', '')}")
                
                data["medications"] = valid_meds
                return data
            except json.JSONDecodeError as e:
                logger.error(f"Le LLM a retourné un JSON invalide: {str(e)}")
                raise ValueError("LLM JSON Generation Failed")