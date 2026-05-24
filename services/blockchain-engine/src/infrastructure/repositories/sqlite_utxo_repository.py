import aiosqlite
import os
import json
from typing import List
from src.application.ports.utxo_repository import UTXORepository
from medchain_shared.dtos.utxo import UTXOModel
from medchain_shared.utils.logger import setup_logger
from src.domain.block import Block
from src.domain.transaction import Transaction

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
                CREATE TABLE IF NOT EXISTS blocks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    block_index INTEGER NOT NULL UNIQUE,
                    timestamp REAL NOT NULL,
                    previous_hash TEXT NOT NULL,
                    nonce INTEGER NOT NULL,
                    hash TEXT NOT NULL UNIQUE,
                    transactions TEXT NOT NULL
                )
            ''')
            await db.execute('''
                CREATE TABLE IF NOT EXISTS utxos (
                    utxo_id TEXT PRIMARY KEY,
                    prescription_id TEXT NOT NULL,
                    content_hash TEXT,
                    molecule_hash TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    box_index INTEGER NOT NULL,
                    nonce TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    is_spent BOOLEAN NOT NULL,
                    spent_at TEXT
                )
            ''')
            
            # Migration si la colonne content_hash n'existe pas
            try:
                await db.execute('ALTER TABLE utxos ADD COLUMN content_hash TEXT')
            except aiosqlite.OperationalError:
                pass # La colonne existe déjà
            # Create an index on prescription_id for faster lookups later
            await db.execute('CREATE INDEX IF NOT EXISTS idx_prescription_id ON utxos(prescription_id)')
            
            # Genesis block if empty
            cursor = await db.execute("SELECT count(*) FROM blocks")
            count = (await cursor.fetchone())[0]
            if count == 0:
                await db.execute('''
                    INSERT INTO blocks (block_index, timestamp, previous_hash, nonce, hash, transactions)
                    VALUES (0, 0, '0', 0, 'genesis_hash', '[]')
                ''')
            await db.commit()
            logger.info(f"💾 Base de données SQLite prête : {self.db_path}")

    async def get_latest_block_hash(self) -> str:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT hash, block_index FROM blocks ORDER BY block_index DESC LIMIT 1")
            row = await cursor.fetchone()
            return row[0] if row else "0"

    async def get_latest_block_index(self) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT block_index FROM blocks ORDER BY block_index DESC LIMIT 1")
            row = await cursor.fetchone()
            return row[0] if row else 0

    async def get_block(self, index: int) -> Block:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT block_index, timestamp, previous_hash, nonce, hash, transactions FROM blocks WHERE block_index = ?",
                (index,)
            )
            row = await cursor.fetchone()
            if not row:
                return None
            block_index, timestamp, previous_hash, nonce, hash_val, txs_json = row
            txs_data = json.loads(txs_json)
            transactions = [Transaction.from_dict(tx) for tx in txs_data]
            block = Block(
                index=block_index,
                transactions=transactions,
                previous_hash=previous_hash,
                nonce=nonce
            )
            block.timestamp = timestamp
            block.hash = hash_val
            return block

    async def get_recent_blocks(self, limit: int = 20, offset: int = 0) -> List[Block]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT block_index FROM blocks ORDER BY block_index DESC LIMIT ? OFFSET ?",
                (limit, offset)
            )
            rows = await cursor.fetchall()
            blocks = []
            for row in rows:
                block = await self.get_block(row[0])
                if block:
                    blocks.append(block)
            return blocks

    async def save_block_and_update_utxos(self, block) -> None:
        import json
        async with aiosqlite.connect(self.db_path) as db:
            try:
                # 1. Sauvegarder le bloc
                await db.execute('''
                    INSERT INTO blocks (block_index, timestamp, previous_hash, nonce, hash, transactions)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    block.index,
                    block.timestamp,
                    block.previous_hash,
                    block.nonce,
                    block.hash,
                    json.dumps([tx.to_dict() for tx in block.transactions])
                ))
                
                # 2. Appliquer les transactions aux UTXOs
                for tx in block.transactions:
                    if tx.tx_type.value == "MINT":
                        utxos_data = tx.payload.get("utxos", [])
                        for u in utxos_data:
                            await db.execute('''
                                INSERT OR IGNORE INTO utxos 
                                (utxo_id, prescription_id, content_hash, molecule_hash, quantity, box_index, nonce, created_at, is_spent, spent_at)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ''', (
                                u["utxo_id"], u["prescription_id"], u.get("content_hash"), u["molecule_hash"], 
                                u["quantity"], u["box_index"], u["nonce"], 
                                u["created_at"], u["is_spent"], u["spent_at"]
                            ))
                    elif tx.tx_type.value == "SPEND":
                        utxo_ids = tx.payload.get("utxo_ids", [])
                        spent_at = tx.payload.get("spent_at")
                        if utxo_ids:
                            placeholders = ','.join('?' for _ in utxo_ids)
                            query = f"UPDATE utxos SET is_spent = 1, spent_at = ? WHERE utxo_id IN ({placeholders})"
                            await db.execute(query, [spent_at] + utxo_ids)
                
                await db.commit()
                logger.info(f"✅ Bloc {block.index} sauvegardé (Hash: {block.hash[:8]}...)")
            except Exception as e:
                await db.rollback()
                logger.error(f"❌ Erreur lors de l'enregistrement du bloc : {str(e)}")
                raise

    async def save_bulk(self, utxos: List[UTXOModel]) -> None:
        """Sauvegarde une liste d'UTXOs dans la base de données de manière transactionnelle."""
        if not utxos:
            return
            
        async with aiosqlite.connect(self.db_path) as db:
            query = '''
                INSERT INTO utxos 
                (utxo_id, prescription_id, content_hash, molecule_hash, quantity, box_index, nonce, created_at, is_spent, spent_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            '''
            values = [
                (
                    u.utxo_id, 
                    u.prescription_id, 
                    u.content_hash,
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

    def _row_to_model(self, row: tuple) -> UTXOModel:
        # Check if content_hash column exists in the row (length 10)
        has_content_hash = len(row) > 9
        return UTXOModel(
            utxo_id=row[0],
            prescription_id=row[1],
            content_hash=row[2] if has_content_hash else None,
            molecule_hash=row[3] if has_content_hash else row[2],
            quantity=row[4] if has_content_hash else row[3],
            box_index=row[5] if has_content_hash else row[4],
            nonce=row[6] if has_content_hash else row[5],
            created_at=row[7] if has_content_hash else row[6],
            is_spent=bool(row[8] if has_content_hash else row[7]),
            spent_at=row[9] if has_content_hash else row[8]
        )

    async def get_by_prescription_id(self, prescription_id: str) -> List[UTXOModel]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT * FROM utxos WHERE prescription_id = ?", 
                (prescription_id,)
            )
            rows = await cursor.fetchall()
            return [self._row_to_model(row) for row in rows]

    async def get_by_content_hash(self, content_hash: str) -> List[UTXOModel]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "SELECT * FROM utxos WHERE content_hash = ?", 
                (content_hash,)
            )
            rows = await cursor.fetchall()
            return [self._row_to_model(row) for row in rows]

    async def get_by_ids(self, utxo_ids: List[str]) -> List[UTXOModel]:
        if not utxo_ids:
            return []
        
        placeholders = ','.join('?' for _ in utxo_ids)
        query = f"SELECT * FROM utxos WHERE utxo_id IN ({placeholders})"
        
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(query, utxo_ids)
            rows = await cursor.fetchall()
            return [self._row_to_model(row) for row in rows]

    async def mark_as_spent(self, utxo_ids: List[str], spent_at_iso: str) -> int:
        if not utxo_ids:
            return 0
            
        placeholders = ','.join('?' for _ in utxo_ids)
        query = f"UPDATE utxos SET is_spent = 1, spent_at = ? WHERE utxo_id IN ({placeholders})"
        params = [spent_at_iso] + utxo_ids
        
        async with aiosqlite.connect(self.db_path) as db:
            try:
                cursor = await db.execute(query, params)
                await db.commit()
                return cursor.rowcount
            except Exception as e:
                await db.rollback()
                logger.error(f"❌ Erreur lors du marquage (is_spent) : {str(e)}")
                raise

    async def get_stats(self) -> dict:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT count(*) FROM utxos")
            total_utxos = (await cursor.fetchone())[0]
            
            cursor = await db.execute("SELECT count(*) FROM utxos WHERE is_spent = 1")
            spent_utxos = (await cursor.fetchone())[0]
            
            cursor = await db.execute("SELECT count(DISTINCT prescription_id) FROM utxos")
            total_prescriptions = (await cursor.fetchone())[0]
            
            return {
                "total_utxos": total_utxos,
                "spent_utxos": spent_utxos,
                "available_utxos": total_utxos - spent_utxos,
                "total_prescriptions": total_prescriptions
            }
