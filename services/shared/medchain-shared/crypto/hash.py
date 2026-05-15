import hashlib
import json
from typing import Any, Dict

def generate_sha3_512(data: str | bytes) -> str:
    """Génère un hash SHA3-512 robuste à partir d'une chaîne ou de bytes."""
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha3_512(data).hexdigest()

def hash_payload(payload: Dict[str, Any], nonce: str = "") -> str:
    """
    Sérialise un dictionnaire de manière déterministe (Zero Clear Data) 
    et génère son empreinte cryptographique.
    Inclut un nonce pour prévenir les attaques par Rainbow Tables ou force brute.
    """
    # Sérialisation déterministe garantie (tri alphabétique des clés, sans espaces superflus)
    serialized = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    
    # Concaténation avec le nonce cryptographique
    combined = f"{serialized}{nonce}"
    return generate_sha3_512(combined)
