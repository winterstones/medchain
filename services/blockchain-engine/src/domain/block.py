from typing import List, Dict, Any
import time
import hashlib
import json
from src.domain.transaction import Transaction

class Block:
    def __init__(self, index: int, transactions: List[Transaction], previous_hash: str, nonce: int = 0, timestamp: float = None, hash: str = None):
        self.index = index
        self.transactions = transactions
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.timestamp = timestamp or time.time()
        self.hash = hash or self.calculate_hash()
        
    def calculate_hash(self) -> str:
        txs_data = [tx.to_dict() for tx in self.transactions]
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": txs_data,
            "previous_hash": self.previous_hash,
            "nonce": self.nonce
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "transactions": [tx.to_dict() for tx in self.transactions],
            "previous_hash": self.previous_hash,
            "nonce": self.nonce,
            "hash": self.hash
        }
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Block':
        return cls(
            index=data["index"],
            transactions=[Transaction.from_dict(tx) for tx in data["transactions"]],
            previous_hash=data["previous_hash"],
            nonce=data["nonce"],
            timestamp=data["timestamp"],
            hash=data["hash"]
        )
