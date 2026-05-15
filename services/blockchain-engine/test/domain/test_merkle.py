import pytest
from src.domain.merkle import MerkleTree
from medchain_shared.crypto.hash import generate_sha3_512

def test_merkle_tree_empty():
    """Vérifie qu'on ne peut pas créer un arbre sans feuilles."""
    with pytest.raises(ValueError, match="Cannot build a Merkle Tree with empty leaves"):
        MerkleTree([])

def test_merkle_tree_even_leaves():
    """Vérifie la construction classique avec un nombre pair de feuilles."""
    leaves = [generate_sha3_512(f"leaf_{i}") for i in range(4)]
    tree = MerkleTree(leaves)
    
    assert tree.root is not None
    # Niveau 0: 4 feuilles, Niveau 1: 2 noeuds, Niveau 2: 1 racine
    assert len(tree.tree) == 3
    assert len(tree.tree[0]) == 4

def test_merkle_tree_odd_leaves():
    """Vérifie la construction avec un nombre impair (duplication du dernier noeud)."""
    leaves = [generate_sha3_512(f"leaf_{i}") for i in range(3)]
    tree = MerkleTree(leaves)
    
    assert tree.root is not None
    # Niveau 0: 3 feuilles, Niveau 1: 2 noeuds (dont 1 issu de la duplication), Niveau 2: 1 racine
    assert len(tree.tree) == 3

def test_merkle_proof_verification():
    """Vérifie que la preuve cryptographique générée est validée avec succès."""
    leaves = [generate_sha3_512(f"leaf_{i}") for i in range(5)]
    tree = MerkleTree(leaves)
    
    # On teste la preuve pour chaque feuille
    for i, leaf in enumerate(leaves):
        proof = tree.get_proof(i)
        is_valid = MerkleTree.verify_proof(leaf, proof, tree.root)
        assert is_valid is True, f"La preuve a échoué pour la feuille {i}"

def test_invalid_merkle_proof():
    """Vérifie qu'une preuve échoue si la donnée a été falsifiée."""
    leaves = [generate_sha3_512(f"leaf_{i}") for i in range(4)]
    tree = MerkleTree(leaves)
    
    # On récupère la preuve valide pour la première feuille
    proof = tree.get_proof(0)
    
    # On essaie de vérifier la preuve avec une fausse donnée (fraude)
    fake_leaf = generate_sha3_512("fake_medication")
    assert MerkleTree.verify_proof(fake_leaf, proof, tree.root) is False