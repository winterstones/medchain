from typing import List, Dict, Any, Tuple
from src.domain.utxo_factory import UTXOFactory
from src.domain.merkle import MerkleTree
from src.application.ports.utxo_repository import UTXORepository
from medchain_shared.dtos.utxo import UTXOModel
from medchain_shared.utils.logger import setup_logger

logger = setup_logger("blockchain-engine")

class MintUTXOsUseCase:
    """
    Cas d'usage : Émission de nouveaux UTXOs à partir d'une ordonnance scannée.
    """
    def __init__(self, utxo_repository: UTXORepository):
        # Injection de dépendance du Port (Inversion de contrôle)
        self.utxo_repository = utxo_repository

    async def execute(self, prescription_id: str, medications: List[Dict[str, Any]]) -> Tuple[List[UTXOModel], str]:
        logger.info(f"Début de la tokenisation pour l'ordonnance {prescription_id}")

        # 0. Vérification d'Idempotence : L'ordonnance a-t-elle déjà été tokenisée ?
        existing_utxos = await self.utxo_repository.get_by_prescription_id(prescription_id)
        if existing_utxos:
            logger.info("Ordonnance déjà tokenisée, retour des UTXOs existants (Idempotence).")
            utxo_hashes = [u.utxo_id for u in existing_utxos]
            merkle_tree = MerkleTree(utxo_hashes)
            return existing_utxos, merkle_tree.root

        # 1. Utilisation du Domaine pour générer les UTXOs
        utxos = UTXOFactory.mint_utxos_from_prescription(prescription_id, medications)
        if not utxos:
            logger.warning("Aucun médicament à tokeniser.")
            return [], ""

        # 2. Utilisation du Domaine pour générer l'Arbre de Merkle
        utxo_hashes = [u.utxo_id for u in utxos]
        merkle_tree = MerkleTree(utxo_hashes)
        merkle_root = merkle_tree.root

        # 3. Sauvegarde via le Port (l'infrastructure réelle sera injectée plus tard)
        await self.utxo_repository.save_bulk(utxos)
        
        logger.info(f"{len(utxos)} UTXOs générés avec succès. Merkle Root: {merkle_root}")
        
        # 4. Retour des résultats pour que l'Interface (main.py) puisse les publier dans RabbitMQ
        return utxos, merkle_root