from typing import List, Dict, Any, Tuple
from src.domain.utxo_factory import UTXOFactory
from src.domain.merkle import MerkleTree
from src.application.ports.utxo_repository import UTXORepository
from src.core.mempool import mempool
from src.domain.transaction import Transaction, TransactionType
from medchain_shared.dtos.utxo import UTXOModel
import hashlib
import json
from medchain_shared.utils.logger import setup_logger

logger = setup_logger("blockchain-engine")

class MintUTXOsUseCase:
    """
    Cas d'usage : Émission de nouveaux UTXOs à partir d'une ordonnance scannée.
    """
    def __init__(self, utxo_repository: UTXORepository):
        # Injection de dépendance du Port (Inversion de contrôle)
        self.utxo_repository = utxo_repository

    async def execute(self, prescription_id: str, content_hash: str, medications: List[Dict[str, Any]]) -> Tuple[List[UTXOModel], str]:
        logger.info(f"Début de la tokenisation pour l'ordonnance {prescription_id} (Hash: {content_hash})")

        # 0. Vérification d'Idempotence : L'ordonnance a-t-elle déjà été tokenisée ?
        existing_utxos = await self.utxo_repository.get_by_content_hash(content_hash)
        if existing_utxos:
            logger.info("Ordonnance déjà tokenisée, retour des UTXOs existants (Idempotence).")
            original_prescription_id = existing_utxos[0].prescription_id
            utxo_hashes = [u.utxo_id for u in existing_utxos]
            merkle_tree = MerkleTree(utxo_hashes)
            
            # Publier l'événement au WebSocket (car la transaction ne passera pas par le mempool/mineur)
            from src.infrastructure.p2p.node import p2p_node
            tx_payload = {
                "prescription_id": original_prescription_id,
                "merkle_root": merkle_tree.root,
                "utxos": [u.model_dump(mode="json") for u in existing_utxos]
            }
            tx_id_str = json.dumps(tx_payload, sort_keys=True)
            tx_id = hashlib.sha256(tx_id_str.encode()).hexdigest()
            tx = Transaction(tx_id=tx_id, tx_type=TransactionType.MINT, payload=tx_payload)
            tx.correlation_id = getattr(self, "current_correlation_id", None)
            
            await p2p_node.publish_mint_success(tx)
            
            return existing_utxos, merkle_tree.root

        # 1. Utilisation du Domaine pour générer les UTXOs
        utxos = UTXOFactory.mint_utxos_from_prescription(prescription_id, content_hash, medications)
        if not utxos:
            logger.warning("Aucun médicament à tokeniser.")
            return [], ""

        # 2. Utilisation du Domaine pour générer l'Arbre de Merkle
        utxo_hashes = [u.utxo_id for u in utxos]
        merkle_tree = MerkleTree(utxo_hashes)
        merkle_root = merkle_tree.root

        # 3. Création de la Transaction et ajout au Mempool
        tx_payload = {
            "prescription_id": prescription_id,
            "merkle_root": merkle_root,
            "utxos": [u.model_dump(mode="json") for u in utxos]
        }
        tx_id_str = json.dumps(tx_payload, sort_keys=True)
        tx_id = hashlib.sha256(tx_id_str.encode()).hexdigest()
        
        tx = Transaction(
            tx_id=tx_id,
            tx_type=TransactionType.MINT,
            payload=tx_payload
        )
        
        # Ajout du correlation_id dynamiquement pour le Miner (pour notifier le client final)
        # Note: on le met hors payload si on ne veut pas qu'il affecte le hash, ou dedans
        # On va l'ajouter au tx object comme metadata non hachée
        tx.correlation_id = getattr(self, "current_correlation_id", None)
        
        await mempool.add_transaction(tx)
        
        logger.info(f"{len(utxos)} UTXOs mis en attente dans le Mempool. Merkle Root: {merkle_root}")
        
        # 4. Retour des résultats
        return utxos, merkle_root