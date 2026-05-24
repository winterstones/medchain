from abc import ABC, abstractmethod
from typing import List
from medchain_shared.dtos.utxo import UTXOModel

class UTXORepository(ABC):
    """
    Port (Interface) définissant comment le domaine interagit avec le stockage des UTXOs.
    L'implémentation réelle (ex: MongoDB, Redis, PostgreSQL) se fera dans l'Infrastructure.
    """
    @abstractmethod
    async def save_bulk(self, utxos: List[UTXOModel]) -> None:
        pass

    @abstractmethod
    async def get_by_prescription_id(self, prescription_id: str) -> List[UTXOModel]:
        pass

    @abstractmethod
    async def get_by_content_hash(self, content_hash: str) -> List[UTXOModel]:
        pass

    @abstractmethod
    async def get_by_ids(self, utxo_ids: List[str]) -> List[UTXOModel]:
        pass

    @abstractmethod
    async def mark_as_spent(self, utxo_ids: List[str], spent_at_iso: str) -> int:
        pass