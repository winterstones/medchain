import secrets
from typing import List, Dict, Any
from medchain_shared.crypto.hash import generate_sha3_512, hash_payload
from medchain_shared.dtos.utxo import UTXOModel

class UTXOFactory:
    """
    Règles métier de conversion : Prescription -> UTXOs.
    Applique le principe Privacy By Design / Zero Clear Data.
    """

    @staticmethod
    def generate_nonce() -> str:
        """Génère un sel cryptographique aléatoire de haute entropie."""
        return secrets.token_hex(32)

    @staticmethod
    def mint_utxos_from_prescription(
        prescription_id: str, 
        content_hash: str,
        medications: List[Dict[str, Any]]
    ) -> List[UTXOModel]:
        """
        Tokenise une ordonnance unitairement. 
        Si on prescrit 3 boîtes de Doliprane, génère 3 UTXOs distincts.
        """
        utxos = []
        
        for med in medications:
            molecule_name = med.get("molecule", "").lower().strip()
            total_quantity = int(med.get("quantity", 1))
            
            for box_index in range(1, total_quantity + 1):
                nonce = UTXOFactory.generate_nonce()
                
                # Hachage destructif de la donnée médicale pour la confidentialité (salé avec le nonce)
                molecule_hash = generate_sha3_512(f"{molecule_name}{nonce}")
                
                # Le payload de base qui constituera l'empreinte de l'UTXO
                payload = {
                    "prescription_id": prescription_id,
                    "molecule_hash": molecule_hash,
                    "box_index": box_index
                }
                
                utxo_id = hash_payload(payload, nonce)
                utxos.append(UTXOModel(utxo_id=utxo_id, prescription_id=prescription_id, content_hash=content_hash, molecule_hash=molecule_hash, box_index=box_index, nonce=nonce))
                
        return utxos
