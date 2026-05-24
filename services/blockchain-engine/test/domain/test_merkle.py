import pytest
from src.domain.merkle import MerkleTree

def test_merkle_tree_empty():
    with pytest.raises(ValueError, match="Cannot build a Merkle Tree with empty leaves"):
        tree = MerkleTree([])

def test_merkle_tree_single_leaf():
    tree = MerkleTree(["hash1"])
    assert tree.root == "hash1"

def test_merkle_tree_reproducibility():
    leaves = ["hash1", "hash2", "hash3"]
    tree1 = MerkleTree(leaves)
    tree2 = MerkleTree(leaves)
    assert tree1.root == tree2.root
    assert tree1.root != ""

def test_merkle_tree_tampering():
    leaves1 = ["hash1", "hash2", "hash3"]
    leaves2 = ["hash1", "tampered", "hash3"]
    tree1 = MerkleTree(leaves1)
    tree2 = MerkleTree(leaves2)
    assert tree1.root != tree2.root