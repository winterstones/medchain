import asyncio
import time
from src.core.mempool import mempool
from src.domain.block import Block
from src.infrastructure.repositories.sqlite_utxo_repository import SQLiteUTXORepository
from src.infrastructure.p2p.node import p2p_node
from medchain_shared.utils.logger import setup_logger

logger = setup_logger("miner")

class Miner:
    def __init__(self, repository: SQLiteUTXORepository, difficulty: int = 3):
        self.repository = repository
        self.difficulty = difficulty
        self.is_mining = False
        
    async def start(self):
        self.is_mining = True
        logger.info(f"⛏️  Mineur démarré (Difficulté: {self.difficulty})")
        asyncio.create_task(self._mining_loop())
        
    def stop(self):
        self.is_mining = False
        
    async def _mining_loop(self):
        while self.is_mining:
            transactions = await mempool.get_all_transactions()
            
            if not transactions:
                await asyncio.sleep(1)
                continue
                
            logger.info(f"⛏️  {len(transactions)} transactions trouvées dans le Mempool. Début du minage...")
            
            # Prendre les transactions et commencer à miner
            prev_hash = await self.repository.get_latest_block_hash()
            prev_index = await self.repository.get_latest_block_index()
            
            # Simple proof of work (non-bloquant grâce à des pauses)
            nonce = 0
            prefix = '0' * self.difficulty
            
            # Création du bloc candidat
            block = Block(
                index=prev_index + 1,
                transactions=transactions,
                previous_hash=prev_hash,
                nonce=nonce
            )
            
            start_time = time.time()
            mined = False
            
            while self.is_mining:
                block.nonce = nonce
                block.timestamp = time.time()
                current_hash = block.calculate_hash()
                
                if current_hash.startswith(prefix):
                    block.hash = current_hash
                    mined = True
                    break
                    
                nonce += 1
                # Yield context to event loop every 10000 iterations to avoid blocking
                if nonce % 10000 == 0:
                    await asyncio.sleep(0.01)
                    # Check if another node mined a block in the meantime
                    new_prev_hash = await self.repository.get_latest_block_hash()
                    if new_prev_hash != prev_hash:
                        logger.warning("Un autre nœud a trouvé un bloc. Annulation de ce minage.")
                        break

            if mined:
                duration = time.time() - start_time
                logger.info(f"💎 Bloc {block.index} miné en {duration:.2f}s ! Hash: {block.hash}")
                
                # Sauvegarde locale
                await self.repository.save_block_and_update_utxos(block)
                
                # Retire les transactions du mempool
                tx_ids = [tx.tx_id for tx in block.transactions]
                await mempool.remove_transactions(tx_ids)
                
                # Broadcaster au réseau
                await p2p_node.broadcast_block(block)
                
                # Publier les événements pour le WebSocket (API Gateway)
                for tx in block.transactions:
                    if tx.tx_type.value == "MINT" and hasattr(tx, "correlation_id") and tx.correlation_id:
                        await p2p_node.publish_mint_success(tx)
            
            await asyncio.sleep(1)
