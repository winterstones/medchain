import re
import json
import hashlib

# Mock LLM response representing the new prompt output
medications = [
    {"molecule": "Doliprane", "dosage": "1000mg", "quantity": "1 boîte"},
    {"molecule": "Amoxicilline", "dosage": "500 mg", "quantity": "30 comprimés"},
    {"molecule": "Aspirine", "quantity": "2"} # No dosage explicitly provided by LLM
]

metadata = {"doctor": "dr house", "patient": "john doe", "date": "10/10/2026"}

canonical_meds = []

for m in medications:
    raw_qty = str(m.get("quantity", "1"))
    qty_match = re.search(r'\d+', raw_qty)
    qty = int(qty_match.group()) if qty_match else 1
    
    canonical_meds.append({
        "molecule": m.get("molecule", "").lower().strip(),
        "dosage": str(m.get("dosage", "N/A")).lower().strip(),
        "quantity": qty
    })

canonical_meds.sort(key=lambda x: x["molecule"])
    
hash_input = {
    "medications": canonical_meds,
    "doctor": metadata.get("doctor", "").lower().strip(),
    "patient": metadata.get("patient", "").lower().strip(),
    "date": metadata.get("date", "").strip()
}
content_hash = hashlib.sha256(json.dumps(hash_input, sort_keys=True).encode("utf-8")).hexdigest()

print("--- Parsed Medications Data ---")
print(json.dumps(canonical_meds, indent=2))
print("--- Resulting SHA256 Hash ---")
print(content_hash)
