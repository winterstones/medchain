from typing import List, Dict, Any
from enum import Enum
import time
import hashlib
import json

class TransactionType(Enum):
    MINT = "MINT"
    SPEND = "SPEND"

class Transaction:
    def __init__(self, tx_id: str, tx_type: TransactionType, payload: Dict[str, Any], timestamp: float = None):
        self.tx_id = tx_id
        self.tx_type = tx_type
        self.payload = payload
        self.timestamp = timestamp or time.time()
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "tx_id": self.tx_id,
            "tx_type": self.tx_type.value,
            "payload": self.payload,
            "timestamp": self.timestamp
        }
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Transaction':
        return cls(
            tx_id=data["tx_id"],
            tx_type=TransactionType(data["tx_type"]),
            payload=data["payload"],
            timestamp=data["timestamp"]
        )
