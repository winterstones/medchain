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
        # Au lieu d'un vrai INSERT en base, on ajoute simplement à notre liste locale
        self.saved_utxos.extend(utxos)

# ---------------------------------------------------------
# 2. LES TESTS UNITAIRES
# ---------------------------------------------------------
@pytest.mark.asyncio
async def test_mint_utxos_use_case_success():
    """Vérifie le flux nominal de création d'UTXOs."""
    # Arrange : On injecte notre fausse base de données
    fake_repo = FakeUTXORepository()
    use_case = MintUTXOsUseCase(utxo_repository=fake_repo)
    
    prescription_id = "rx-12345"
    medications = [{"molecule": "Paracetamol", "quantity": 2}]

    # Act : On exécute le cas d'usage
    utxos, merkle_root = await use_case.execute(prescription_id, medications)

    # Assert : On vérifie les retours
    assert len(utxos) == 2
    assert merkle_root != ""
    
    # Assert CRUCIAL : On vérifie que le Use Case a bien sauvegardé les données dans le port !
    assert len(fake_repo.saved_utxos) == 2
    assert fake_repo.saved_utxos[0].prescription_id == prescription_id
    assert fake_repo.saved_utxos[0].box_index == 1
    
    # Vérifie que la molécule a bien été hachée et non stockée en clair
    assert "Paracetamol" not in fake_repo.saved_utxos[0].molecule_hash