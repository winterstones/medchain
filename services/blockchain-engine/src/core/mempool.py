import asyncio
from typing import List, Dict
from src.domain.transaction import Transaction
from medchain_shared.utils.logger import setup_logger

logger = setup_logger("mempool")

class Mempool:
    def __init__(self):
        self._transactions: Dict[str, Transaction] = {}
        self._lock = asyncio.Lock()
        
    async def add_transaction(self, tx: Transaction):
        async with self._lock:
            if tx.tx_id not in self._transactions:
                self._transactions[tx.tx_id] = tx
                logger.info(f"Transaction {tx.tx_id} ajoutée au Mempool.")
                
    async def get_all_transactions(self) -> List[Transaction]:
        async with self._lock:
            return list(self._transactions.values())
            
    async def remove_transactions(self, tx_ids: List[str]):
        async with self._lock:
            for tx_id in tx_ids:
                if tx_id in self._transactions:
                    del self._transactions[tx_id]
            logger.info(f"{len(tx_ids)} transactions retirées du Mempool.")

# Instance globale
mempool = Mempool()
