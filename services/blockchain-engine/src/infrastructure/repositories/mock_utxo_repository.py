import json
import os
from typing import List
from src.application.ports.utxo_repository import UTXORepository
from medchain_shared.dtos.utxo import UTXOModel
from medchain_shared.utils.logger import setup_logger

logger = setup_logger("mock-utxo-repository")

class MockUTXORepository(UTXORepository):
    def __init__(self, file_path: str = "/tmp/mock_utxos.json"):
        self.file_path = file_path
        # Ensure the file exists
        if not os.path.exists(self.file_path):
            with open(self.file_path, "w") as f:
                json.dump([], f)

    async def save_bulk(self, utxos: List[UTXOModel]) -> None:
        try:
            with open(self.file_path, "r") as f:
                data = json.load(f)
        except Exception:
            data = []

        for utxo in utxos:
            data.append(utxo.model_dump())
            logger.info(f"Mock Save UTXO: {utxo.utxo_id}")

        with open(self.file_path, "w") as f:
            json.dump(data, f, indent=2)
