from typing import List, Dict
from medchain_shared.crypto.hash import generate_sha3_512

class MerkleTree:
    """
    Implémentation d'un Arbre de Merkle binaire basé sur SHA3-512.
    Assure l'intégrité globale d'un ensemble d'UTXOs.
    """
    def __init__(self, leaves: List[str]):
        if not leaves:
            raise ValueError("Cannot build a Merkle Tree with empty leaves.")
        self.leaves = leaves
        self.tree: List[List[str]] = [self.leaves]
        self.root = self._build_tree()

    def _build_tree(self) -> str:
        current_level = self.leaves
        
        while len(current_level) > 1:
            next_level = []
            for i in range(0, len(current_level), 2):
                left = current_level[i]
                # Si le nombre de nœuds est impair, on duplique le dernier pour équilibrer l'arbre
                right = current_level[i + 1] if i + 1 < len(current_level) else left
                
                combined_hash = generate_sha3_512(f"{left}{right}")
                next_level.append(combined_hash)
            
            self.tree.append(next_level)
            current_level = next_level
            
        return current_level[0]

    def get_proof(self, leaf_index: int) -> List[Dict[str, str]]:
        """
        Génère une preuve d'inclusion cryptographique (Merkle Proof) pour une feuille.
        """
        if leaf_index < 0 or leaf_index >= len(self.leaves):
            raise IndexError("Leaf index is out of bounds.")

        proof = []
        current_index = leaf_index

        # Parcours de l'arbre de bas en haut (sans inclure la racine)
        for level in self.tree[:-1]:
            is_right_node = current_index % 2 != 0
            sibling_index = current_index - 1 if is_right_node else current_index + 1
            direction = 'left' if is_right_node else 'right'

            # Gérer le nœud frère (potentiellement dupliqué si arbre impair)
            sibling_hash = level[sibling_index] if sibling_index < len(level) else level[current_index]

            proof.append({"hash": sibling_hash, "direction": direction})
            current_index = current_index // 2 # Remonter au parent

        return proof

    @staticmethod
    def verify_proof(leaf_hash: str, proof: List[Dict[str, str]], root_hash: str) -> bool:
        """Vérifie mathématiquement une preuve sans avoir besoin de l'arbre entier."""
        computed_hash = leaf_hash
        for step in proof:
            if step['direction'] == 'left':
                computed_hash = generate_sha3_512(f"{step['hash']}{computed_hash}")
            else:
                computed_hash = generate_sha3_512(f"{computed_hash}{step['hash']}")
        return computed_hash == root_hash
