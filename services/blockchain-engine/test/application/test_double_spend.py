import pytest
from src.application.use_cases.spend_utxos import SpendUTXOsUseCase, DoubleSpendError, UTXONotFoundError
from medchain_shared.dtos.utxo import UTXOModel
import uuid

class MockUTXORepository:
    def __init__(self):
        self.utxos = {}
        
    async def get_by_ids(self, utxo_ids: list[str]):
        return [self.utxos.get(uid) for uid in utxo_ids if uid in self.utxos]
        
    async def get_by_prescription_id(self, prescription_id: str):
        pass
        
    async def get_by_content_hash(self, content_hash: str):
        pass
        
    async def save_bulk(self, utxos):
        pass
        
    async def mark_as_spent(self, utxo_ids, spent_at_iso):
        for uid in utxo_ids:
            if uid in self.utxos:
                self.utxos[uid].is_spent = True
                self.utxos[uid].spent_at = spent_at_iso
        return len(utxo_ids)

    async def update(self, utxo: UTXOModel):
        self.utxos[utxo.utxo_id] = utxo

@pytest.mark.asyncio
async def test_spend_valid_utxo():
    repo = MockUTXORepository()
    utxo = UTXOModel(
        utxo_id="utxo1",
        prescription_id="MC-123456",
        content_hash="hash1",
        molecule_hash="mol1",
        box_index=1,
        nonce="nonce1",
        is_spent=False
    )
    repo.utxos["utxo1"] = utxo
    
    use_case = SpendUTXOsUseCase(repo)
    result = await use_case.execute(["utxo1"])
    
    assert result == 1
    # Le repository local (Mock) n'est pas mis à jour directement
    # car la transaction passe par le mempool.

@pytest.mark.asyncio
async def test_double_spend_error():
    repo = MockUTXORepository()
    utxo = UTXOModel(
        utxo_id="utxo1",
        prescription_id="MC-123456",
        content_hash="hash1",
        molecule_hash="mol1",
        box_index=1,
        nonce="nonce1",
        is_spent=True # Already spent
    )
    repo.utxos["utxo1"] = utxo
    
    use_case = SpendUTXOsUseCase(repo)
    with pytest.raises(DoubleSpendError):
        await use_case.execute(["utxo1"])

@pytest.mark.asyncio
async def test_utxo_not_found_error():
    repo = MockUTXORepository()
    use_case = SpendUTXOsUseCase(repo)
    
    with pytest.raises(UTXONotFoundError):
        await use_case.execute(["nonexistent_utxo"])
