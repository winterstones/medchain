import pytest
from src.domain.utxo_factory import UTXOFactory

def test_mint_utxos_from_prescription_quantity():
    medications = [
        {"molecule": "Doliprane", "quantity": 3}
    ]
    utxos = UTXOFactory.mint_utxos_from_prescription("MC-123456", "contenthash123", medications)
    
    assert len(utxos) == 3
    assert utxos[0].box_index == 1
    assert utxos[1].box_index == 2
    assert utxos[2].box_index == 3
    
    # Nonces must be unique
    nonces = [u.nonce for u in utxos]
    assert len(set(nonces)) == 3

def test_molecule_hash_is_salted():
    medications = [
        {"molecule": "Doliprane", "quantity": 2}
    ]
    utxos = UTXOFactory.mint_utxos_from_prescription("MC-123456", "contenthash123", medications)
    
    assert len(utxos) == 2
    # Even though it's the same molecule, the hash MUST be different because of the nonce salt
    assert utxos[0].molecule_hash != utxos[1].molecule_hash