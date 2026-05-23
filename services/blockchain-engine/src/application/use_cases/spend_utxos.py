from typing import List
from datetime import datetime, timezone
from src.application.ports.utxo_repository import UTXORepository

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
            
        # 3. Validation de la délivrance
        now_iso = datetime.now(timezone.utc).isoformat()
        rows_updated = await self.utxo_repository.mark_as_spent(utxo_ids, now_iso)
        
        return rows_updated
