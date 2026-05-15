import pytest
from src.domain.utxo_factory import UTXOFactory
from medchain_shared.crypto.hash import generate_sha3_512

def test_mint_single_medication_single_box():
    """Test l'émission d'un UTXO pour une ordonnance d'une seule boîte."""
    prescription_id = "rx-12345"
    medications = [{"molecule": "Doliprane", "quantity": 1}]
    
    utxos = UTXOFactory.mint_utxos_from_prescription(prescription_id, medications)
    
    assert len(utxos) == 1
    utxo = utxos[0]
    
    assert utxo.prescription_id == prescription_id
    assert utxo.box_index == 1
    # Vérifie que la donnée médicale est bien hachée (en minuscules pour la normalisation)
    assert utxo.molecule_hash == generate_sha3_512("doliprane")
    assert utxo.nonce is not None
    assert utxo.is_spent is False

def test_mint_single_medication_multiple_boxes():
    """Test l'émission de plusieurs UTXOs pour plusieurs boîtes d'une même molécule."""
    prescription_id = "rx-67890"
    medications = [{"molecule": "Ibuprofene", "quantity": 3}]
    
    utxos = UTXOFactory.mint_utxos_from_prescription(prescription_id, medications)
    
    assert len(utxos) == 3
    assert utxos[0].box_index == 1
    assert utxos[1].box_index == 2
    assert utxos[2].box_index == 3
    
    # Vérifie l'unicité cryptographique via le nonce
    nonces = [u.nonce for u in utxos]
    assert len(set(nonces)) == 3, "Les nonces doivent être uniques pour chaque boîte"
    
    utxo_ids = [u.utxo_id for u in utxos]
    assert len(set(utxo_ids)) == 3, "Chaque UTXO doit avoir un identifiant cryptographique unique"

def test_mint_multiple_medications():
    """Test l'émission d'une ordonnance complexe (plusieurs molécules, quantités différentes)."""
    prescription_id = "rx-complex"
    medications = [
        {"molecule": "Aspirine", "quantity": 2},
        {"molecule": "Amoxicilline", "quantity": 1}
    ]
    
    utxos = UTXOFactory.mint_utxos_from_prescription(prescription_id, medications)
    
    # 2 Aspirines + 1 Amoxicilline = 3 UTXOs au total
    assert len(utxos) == 3