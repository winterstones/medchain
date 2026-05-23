import asyncio
import os
import sys

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "services", "blockchain-engine")))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "services", "shared")))

from src.infrastructure.repositories.sqlite_utxo_repository import SQLiteUTXORepository
from src.application.use_cases.mint_utxos import MintUTXOsUseCase
from src.application.use_cases.get_utxos import GetUTXOsUseCase
from src.application.use_cases.spend_utxos import SpendUTXOsUseCase, DoubleSpendError

async def main():
    # 1. Setup
    db_path = "/tmp/test_blockchain.sqlite"
    if os.path.exists(db_path):
        os.remove(db_path)
        
    repo = SQLiteUTXORepository(db_path=db_path)
    await repo.setup()
    
    mint_uc = MintUTXOsUseCase(repo)
    get_uc = GetUTXOsUseCase(repo)
    spend_uc = SpendUTXOsUseCase(repo)
    
    # 2. Mint
    prescription_id = "test-presc-123"
    medications = [{"molecule": "Doliprane 1000", "quantity": 2}]
    print(f"Minting UTXOs for prescription {prescription_id}...")
    utxos, merkle = await mint_uc.execute(prescription_id, medications)
    print(f"Minted {len(utxos)} UTXOs. Merkle Root: {merkle}")
    
    # 3. Get UTXOs
    fetched_utxos = await get_uc.execute(prescription_id)
    utxo_ids = [u.utxo_id for u in fetched_utxos]
    print(f"Fetched UTXOs: {utxo_ids}")
    
    # 4. Spend First Time (Success)
    print("\nAttempting first spend (pharmacist delivers the boxes)...")
    rows = await spend_uc.execute(utxo_ids)
    print(f"Success! {rows} rows updated. Boxes are now spent.")
    
    # 5. Spend Second Time (Should Fail - Double Spend)
    print("\nAttempting second spend (patient tries another pharmacy)...")
    try:
        await spend_uc.execute(utxo_ids)
        print("FAIL: The double spend was allowed!")
    except DoubleSpendError as e:
        print(f"SUCCESS: Caught DoubleSpendError -> {e}")

if __name__ == "__main__":
    asyncio.run(main())
