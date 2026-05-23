import aiosqlite
import os
from typing import List
from src.application.ports.utxo_repository import UTXORepository
from medchain_shared.dtos.utxo import UTXOModel
from medchain_shared.utils.logger import setup_logger

logger = setup_logger("sqlite-utxo-repository")

class SQLiteUTXORepository(UTXORepository):
    def __init__(self, db_path: str = "/data/blockchain.sqlite"):
        self.db_path = db_path
        
    async def setup(self) -> None:
        """Crée la base de données et la table UTXO si elles n'existent pas."""
        # Ensure the directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS utxos (
                    utxo_id TEXT PRIMARY KEY,
                    prescription_id TEXT NOT NULL,
                    molecule_hash TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    box_index INTEGER NOT NULL,
                    nonce TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    is_spent BOOLEAN NOT NULL,
                    spent_at TEXT
                )
            ''')
            # Create an index on prescription_id for faster lookups later
            await db.execute('CREATE INDEX IF NOT EXISTS idx_prescription_id ON utxos(prescription_id)')
            await db.commit()
            logger.info(f"💾 Base de données SQLite prête : {self.db_path}")

    async def save_bulk(self, utxos: List[UTXOModel]) -> None:
        """Sauvegarde une liste d'UTXOs dans la base de données de manière transactionnelle."""
        if not utxos:
            return
            
        async with aiosqlite.connect(self.db_path) as db:
            query = '''
                INSERT INTO utxos 
                (utxo_id, prescription_id, molecule_hash, quantity, box_index, nonce, created_at, is_spent, spent_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            '''
            values = [
                (
                    u.utxo_id, 
                    u.prescription_id, 
                    u.molecule_hash, 
                    u.quantity, 
                    u.box_index, 
                    u.nonce, 
                    u.created_at.isoformat(), 
                    u.is_spent, 
                    u.spent_at.isoformat() if u.spent_at else None
                )
                for u in utxos
            ]
            
            try:
                await db.executemany(query, values)
                await db.commit()
                logger.info(f"✅ Sauvegardé {len(utxos)} UTXOs dans SQLite.")
            except Exception as e:
                await db.rollback()
                logger.error(f"❌ Erreur lors de la sauvegarde SQLite : {str(e)}")
                raise
