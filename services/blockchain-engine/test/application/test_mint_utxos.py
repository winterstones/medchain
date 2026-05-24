import pytest
from typing import List

from src.application.ports.utxo_repository import UTXORepository
from src.application.use_cases.mint_utxos import MintUTXOsUseCase
from medchain_shared.dtos.utxo import UTXOModel

# ---------------------------------------------------------
# 1. LE FAKE REPOSITORY (Simule la base de données)
# ---------------------------------------------------------
class FakeUTXORepository(UTXORepository):
    def __init__(self):
        self.saved_utxos: List[UTXOModel] = []

    async def save_bulk(self, utxos: List[UTXOModel]) -> None:
        self.saved_utxos.extend(utxos)

    async def get_by_prescription_id(self, prescription_id: str) -> List[UTXOModel]:
        return [u for u in self.saved_utxos if u.prescription_id == prescription_id]
        
    async def get_by_content_hash(self, content_hash: str) -> List[UTXOModel]:
        return [u for u in self.saved_utxos if u.content_hash == content_hash]

    async def get_by_ids(self, utxo_ids: List[str]) -> List[UTXOModel]:
        return [u for u in self.saved_utxos if u.utxo_id in utxo_ids]

    async def mark_as_spent(self, utxo_ids: List[str], spent_at_iso: str) -> int:
        return 0

# ---------------------------------------------------------
# 2. LES TESTS UNITAIRES
# ---------------------------------------------------------
@pytest.mark.asyncio
async def test_mint_utxos_use_case_success():
    """Vérifie le flux nominal de création d'UTXOs."""
    # Arrange : On injecte notre fausse base de données
    fake_repo = FakeUTXORepository()
    use_case = MintUTXOsUseCase(utxo_repository=fake_repo)
    
    prescription_id = "MC-123456"
    content_hash = "some_content_hash"
    medications = [{"molecule": "Paracetamol", "quantity": 2}]

    # Act : On exécute le cas d'usage
    utxos, merkle_root = await use_case.execute(prescription_id, content_hash, medications)

    # Assert : On vérifie les retours
    assert len(utxos) == 2
    assert merkle_root != ""
    
    # Le use_case envoie au mempool et ne sauvegarde pas directement.
    # On vérifie juste que ça n'a pas crashé et renvoyé les bons éléments.