from rapidfuzz import process, fuzz
import re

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
            found_meds.append({"molecule": MEDICATIONS_VOCAB[i], "quantity": 1})
            
    return found_meds
