from rapidfuzz import process, fuzz
import re
import json
import httpx
import logging
from src.core.config import settings

# Mock d'une base de données médicale (ex: base Claude Bernard / ANSM)
# A terme, ceci devrait être chargé depuis une base de données ou un cache Redis
MEDICATIONS_VOCAB = [
    "Paracetamol",
    "Doliprane",
    "Amoxicilline",
    "Ibuprofene",
    "Aspirine",
    "Levothyrox",
    "Spasfon",
    "Kardegic",
    "Lansoprazole",
    "Pantoprazole",
    "Metformine",
    "Tramadol",
    "Corticoides",
    "Prednisone",
    "Augmentin",
    "Clamoxyl",
    "Zolpidem"
]

def normalize_text(text: str) -> str:
    """Normalise la casse et les caractères pour améliorer le fuzzy matching."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s\-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

# Pré-calcul des noms normalisés pour la recherche
MEDICATIONS_VOCAB_NORM = [normalize_text(x) for x in MEDICATIONS_VOCAB]

def correct_medication_name(raw_name: str, score_cutoff: int = 70) -> str:
    """
    Vérifie si le mot extrait par l'OCR ou le LLM correspond (avec tolérance aux erreurs)
    à un médicament connu. Si oui, renvoie le nom exact du dictionnaire.
    Sinon, renvoie le mot original (au cas où ce serait un médicament non listé).
    """
    norm_raw = normalize_text(raw_name)
    if not norm_raw:
        return raw_name
        
    match = process.extractOne(
        norm_raw, 
        MEDICATIONS_VOCAB_NORM,
        scorer=fuzz.token_set_ratio
    )
    
    if match is None:
        return raw_name
        
    # match = (best_match_string, score, match_index)
    best_norm, score, idx = match
    
    if score >= score_cutoff:
        return MEDICATIONS_VOCAB[idx] # On renvoie le vrai nom avec la bonne casse
        
    return raw_name # Score insuffisant, on renvoie ce qu'a trouvé l'IA

def extract_medications_from_text(raw_text: str, score_cutoff: int = 75) -> list:
    """
    Parcourt le texte brut de Tesseract et cherche tous les médicaments
    du vocabulaire qui s'y trouvent en utilisant un partial_ratio.
    """
    norm_text = normalize_text(raw_text)
    found_meds = []
    
    for i, vocab_norm in enumerate(MEDICATIONS_VOCAB_NORM):
        # partial_ratio cherche si la sous-chaîne correspond bien
        score = fuzz.partial_ratio(vocab_norm, norm_text)
        if score >= score_cutoff:
            found_meds.append({"molecule": MEDICATIONS_VOCAB[i], "dosage": "N/A", "quantity": "1"})
            
    return found_meds

def extract_prescription_metadata(raw_text: str) -> dict:
    """
    Extrait les méta-données de l'ordonnance (Docteur, Patient, Date)
    via des expressions régulières simples.
    """
    if not raw_text:
        return {"doctor": "Medecin Inconnu", "patient": "Patient Inconnu", "date": "Date Inconnue"}
        
    # Cherche une date JJ/MM/AAAA ou JJ-MM-AAAA
    date_match = re.search(r"\b(\d{2}[/.-]\d{2}[/.-]\d{4})\b", raw_text)
    date = date_match.group(1) if date_match else "Date Inconnue"
    
    # Cherche "Signed by:" suivi potentiellement de "Dr." puis le nom
    doctor_match = re.search(r"(?i)(?:signed by:?[\s]*)(?:dr\.?[\s]*)?([^\n\r]+)", raw_text)
    if not doctor_match:
        # Cherche juste Dr. ou Docteur suivi du nom sur la même ligne ou la suivante
        doctor_match = re.search(r"(?i)(?:dr\.?|docteur)[\s]*([^\n\r]+)", raw_text)
    
    doctor = doctor_match.group(1).strip().title() if doctor_match else "Medecin Inconnu"
    
    # Cherche Patient, Patiënt, Name:, suivi du nom
    patient_match = re.search(r"(?i)(?:patient|patiënt)(?:\s+name)?:?[\s]*([^\n\r]+)", raw_text)
    if not patient_match:
        patient_match = re.search(r"(?i)(?:m\.|mme|mr)[\s]*([^\n\r]+)", raw_text)
        
    patient = patient_match.group(1).strip().title() if patient_match else "Patient Inconnu"
    
    return {
        "doctor": doctor,
        "patient": patient,
        "date": date
    }

async def extract_prescription_metadata_async(raw_text: str) -> dict:
    """Utilise l'IA (LLM local) pour extraire les métadonnées de manière robuste, avec fallback regex."""
    prompt = f"""
    You are a medical assistant processing an OCR transcript of a medical prescription.
    Extract the following information from the text:
    - The name of the doctor (doctor)
    - The name of the patient (patient)
    - The date of the prescription (date). Format as DD-MM-YYYY. Fix obvious OCR typos in the year (e.g. "1015" or "2O15" should be "2015").

    Return ONLY a valid JSON object with the following keys exactly: "doctor", "patient", "date".
    If a value is not found, use "Inconnu". Do NOT include any markdown formatting or extra text.
    
    Text to process:
    {raw_text}
    """
    
    try:
        timeout = httpx.Timeout(60.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{settings.llm_provider_url}/api/generate",
                json={
                    "model": settings.llm_model_name,
                    "prompt": prompt,
                    "format": "json",
                    "stream": False,
                    "options": {
                        "temperature": 0.0,
                        "seed": 42
                    }
                }
            )
            response.raise_for_status()
            raw_response = response.json().get("response", "").strip()
            
            data = json.loads(raw_response)
            
            def format_name(val, default):
                if not val or str(val).lower() in ["null", "inconnu", "none", ""]:
                    return default
                return str(val).strip().title()
                
            def format_date(val, default):
                if not val or str(val).lower() in ["null", "inconnu", "none", ""]:
                    return default
                date_str = str(val).strip()
                # Correction d'une erreur d'OCR classique: 1015 au lieu de 2015
                date_str = re.sub(r'(\d{2}[/.-]\d{2}[/.-])(?:10|2O)(\d{2})', r'\g<1>20\2', date_str)
                return date_str
            
            return {
                "doctor": format_name(data.get("doctor"), "Medecin Inconnu"),
                "patient": format_name(data.get("patient"), "Patient Inconnu"),
                "date": format_date(data.get("date"), "Date Inconnue")
            }
    except Exception as e:
        logging.getLogger("ai-ocr-service").warning(f"⚠️ Échec du LLM pour les métadonnées, fallback sur Regex: {e}")
        return extract_prescription_metadata(raw_text)
