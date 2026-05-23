import jwt
import logging
from typing import Dict, Any

logger = logging.getLogger("medchain_crypto")

class DecentralizedJWTError(Exception):
    """Exception levée en cas de token invalide (signature, format, expiration)."""
    pass

def verify_decentralized_jwt(token: str) -> Dict[str, Any]:
    """
    Vérifie un JWT auto-signé (Decentralized Auth).
    Le token doit contenir la clé publique au format PEM dans le claim 'pub_key'.
    La signature du token est vérifiée mathématiquement par cette clé publique.
    
    Raises:
        DecentralizedJWTError: Si le token est invalide, expiré ou falsifié.
    """
    try:
        # 1. Décoder les claims sans vérifier la signature pour extraire la clé publique
        unverified_payload = jwt.decode(token, options={"verify_signature": False})
        
        public_key_pem = unverified_payload.get("pub_key")
        if not public_key_pem:
            raise DecentralizedJWTError("Le claim 'pub_key' est manquant dans le JWT.")
            
        # 2. Vérifier la signature mathématique avec la clé publique fournie
        # Utilisation de l'algorithme ES256 (ECDSA) très commun en Web3/Crypto
        payload = jwt.decode(
            token,
            key=public_key_pem,
            algorithms=["ES256", "RS256"],
            options={"verify_signature": True, "verify_exp": True}
        )
        
        return payload
        
    except jwt.ExpiredSignatureError:
        logger.warning("Token JWT expiré.")
        raise DecentralizedJWTError("Le token a expiré.")
    except jwt.InvalidSignatureError:
        logger.warning("Signature cryptographique invalide.")
        raise DecentralizedJWTError("La signature du token est invalide.")
    except jwt.PyJWTError as e:
        logger.warning(f"Erreur de décodage JWT: {str(e)}")
        raise DecentralizedJWTError(f"Token invalide: {str(e)}")
    except Exception as e:
        logger.error(f"Erreur inattendue lors de la vérification du JWT: {str(e)}")
        raise DecentralizedJWTError("Erreur interne lors de la vérification cryptographique.")
