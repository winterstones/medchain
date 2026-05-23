from rapidfuzz import fuzz

def normalize_text(text: str) -> str:
    import re
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s\-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

norm_text1 = normalize_text("lbuprofen - 150mg")
norm_text2 = normalize_text("ibupr0fen - 150mg")
vocab_norm = "ibuprofene"

score1 = fuzz.partial_ratio(vocab_norm, norm_text1)
score2 = fuzz.partial_ratio(vocab_norm, norm_text2)
print(f"Score for 'lbuprofen': {score1}")
print(f"Score for 'ibupr0fen': {score2}")
