import json
import aio_pika
from src.core.config import settings
from src.domain.block import Block
from src.core.mempool import mempool
from src.infrastructure.repositories.sqlite_utxo_repository import SQLiteUTXORepository
from medchain_shared.utils.logger import setup_logger
import os

logger = setup_logger("p2p-node")
node_id = os.environ.get("HOSTNAME", "unknown-node")

class P2PNode:
    def __init__(self):
        self.connection = None
        self.channel = None
        self.repository = SQLiteUTXORepository()
        
    async def start(self):
        self.connection = await aio_pika.connect_robust(settings.rabbitmq_url)
        self.channel = await self.connection.channel()
        
        # Fanout exchange pour le P2P broadcast
        self.exchange = await self.channel.declare_exchange("medchain.blocks.broadcast", aio_pika.ExchangeType.FANOUT)
        
        # Queue exclusive pour ce nœud
        queue = await self.channel.declare_queue("", exclusive=True)
        await queue.bind(self.exchange)
        
        await queue.consume(self._on_block_received)
        logger.info(f"🌐 Nœud P2P {node_id} connecté au réseau P2P et en écoute.")
        
    async def broadcast_block(self, block: Block):
        if not self.exchange:
            return
            
        payload = {
            "node_id": node_id,
            "block": block.to_dict()
        }
        
        message = aio_pika.Message(body=json.dumps(payload).encode())
        await self.exchange.publish(message, routing_key="")
        logger.info(f"📡 Bloc {block.index} diffusé au réseau P2P.")
        
    async def publish_mint_success(self, tx):
        # Pour informer l'API gateway via websocket (event utxo.token.issued)
        # Ceci utilise l'échange principal "medchain.topic.exchange"
        topic_exchange = await self.channel.get_exchange("medchain.topic.exchange")
        
        utxos = tx.payload.get("utxos", [])
        response_payload = {
            "prescription_id": tx.payload.get("prescription_id"),
            "merkle_root": tx.payload.get("merkle_root"),
            "utxos_count": len(utxos),
            "status": "completed"
        }
        
        response_message = aio_pika.Message(
            body=json.dumps(response_payload).encode(),
            correlation_id=tx.correlation_id
        )
        await topic_exchange.publish(response_message, routing_key="utxo.token.issued")
        logger.info(f"📤 WebSocket Notification envoyée pour {tx.payload.get('prescription_id')}")

    async def _on_block_received(self, message: aio_pika.abc.AbstractIncomingMessage):
        async with message.process(ignore_processed=True):
            try:
                body = json.loads(message.body.decode('utf-8'))
                sender_id = body.get("node_id")
                
                if sender_id == node_id:
                    # Ignorer nos propres blocs diffusés
                    await message.ack()
                    return
                    
                block_data = body.get("block")
                block = Block.from_dict(block_data)
                
                logger.info(f"📥 Nouveau bloc {block.index} reçu de {sender_id}. Vérification...")
                
                # Validation ultra-basique (PoW)
                if not block.hash.startswith("000"):  # difficulté=3 codé en dur pour simplification
                    logger.warning(f"Bloc {block.index} rejeté : Mauvais PoW.")
                    await message.ack()
                    return
                    
                prev_hash = await self.repository.get_latest_block_hash()
                if block.previous_hash != prev_hash and block.index > 0:
                    logger.warning(f"Bloc {block.index} rejeté : Désynchronisation de la chaîne.")
                    # En réalité, on ferait une demande de synchronisation ici
                    await message.ack()
                    return
                    
                # Sauvegarde du bloc
                await self.repository.save_block_and_update_utxos(block)
                logger.info(f"✅ Bloc {block.index} validé et ajouté au registre local.")
                
                # Nettoyage du Mempool
                tx_ids = [tx.tx_id for tx in block.transactions]
                await mempool.remove_transactions(tx_ids)
                
                await message.ack()
            except Exception as e:
                logger.error(f"Erreur lors de la réception d'un bloc: {e}")
                await message.ack() # Ack to not block the queue for parsing errors

p2p_node = P2PNode()
