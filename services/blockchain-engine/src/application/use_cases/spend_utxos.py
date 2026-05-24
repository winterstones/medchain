from typing import List
from datetime import datetime, timezone
from src.application.ports.utxo_repository import UTXORepository
from src.core.mempool import mempool
from src.domain.transaction import Transaction, TransactionType
import hashlib
import json

class DoubleSpendError(Exception):
    """Levée quand un pharmacien tente de délivrer une boîte déjà délivrée (is_spent=True)."""
    pass

class UTXONotFoundError(Exception):
    """Levée quand les identifiants UTXO fournis n'existent pas dans le registre."""
    pass

class SpendUTXOsUseCase:
    """
    Cas d'usage : Délivrer (Dépenser) des boîtes de médicaments.
    Vérifie l'Anti-Double Dépense avant d'autoriser la mise à jour de la blockchain.
    """
    def __init__(self, utxo_repository: UTXORepository):
        self.utxo_repository = utxo_repository
        
    async def execute(self, utxo_ids: List[str]) -> int:
        if not utxo_ids:
            return 0
            
        # 1. Vérification des UTXOs existants
        utxos = await self.utxo_repository.get_by_ids(utxo_ids)
        
        if len(utxos) != len(utxo_ids):
            found_ids = {u.utxo_id for u in utxos}
            missing = set(utxo_ids) - found_ids
            raise UTXONotFoundError(f"Les UTXOs suivants sont introuvables : {missing}")
            
        # 2. Protection Anti-Double Dépense
        already_spent = [u.utxo_id for u in utxos if u.is_spent]
        if already_spent:
            raise DoubleSpendError(f"TENTATIVE DE FRAUDE (Double Dépense) détectée sur les UTXOs : {already_spent}")
            
        # 3. Création de la transaction SPEND
        now_iso = datetime.now(timezone.utc).isoformat()
        
        tx_payload = {
            "utxo_ids": utxo_ids,
            "spent_at": now_iso
        }
        tx_id_str = json.dumps(tx_payload, sort_keys=True)
        tx_id = hashlib.sha256(tx_id_str.encode()).hexdigest()
        
        tx = Transaction(
            tx_id=tx_id,
            tx_type=TransactionType.SPEND,
            payload=tx_payload
        )
        
        await mempool.add_transaction(tx)
        
        # On retourne la longueur car l'action est mise en attente
        return len(utxo_ids)
