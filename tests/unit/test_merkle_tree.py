"""
Модульные тесты для Merkle-дерева
"""

import pytest
import json
from typing import Dict, List

from backend.merkle.tree.merkle_tree import MerkleTree, MerkleTreeValidator
from backend.merkle.utils.hash_utils import sha256_hash


class TestMerkleTree:
    """Тесты для класса MerkleTree"""
    
    def test_create_merkle_tree(self):
        """Тест создания Merkle-дерева"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"},
            {"id": "voter3", "public_key": "key3"},
            {"id": "voter4", "public_key": "key4"}
        ]
        
        tree = MerkleTree(voters)
        
        assert tree.get_root_hash() is not None
        assert len(tree.get_root_hash()) == 64  # SHA-256 hex length
        assert tree.get_voter_count() == 4
        assert tree.get_tree_depth() >= 2
    
    def test_create_tree_with_single_voter(self):
        """Тест создания дерева с одним избирателем"""
        voters = [{"id": "voter1", "public_key": "key1"}]
        
        tree = MerkleTree(voters)
        
        assert tree.get_root_hash() is not None
        assert tree.get_voter_count() == 1
        assert tree.get_tree_depth() == 0
    
    def test_create_tree_empty_voters(self):
        """Тест создания дерева с пустым списком избирателей"""
        with pytest.raises(ValueError, match="Список избирателей не может быть пустым"):
            MerkleTree([])
    
    def test_generate_proof(self):
        """Тест генерации доказательства"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"},
            {"id": "voter3", "public_key": "key3"}
        ]
        
        tree = MerkleTree(voters)
        
        # Генерация доказательства для первого избирателя
        proof = tree.generate_proof("voter1")
        
        assert isinstance(proof, list)
        assert len(proof) > 0
        
        # Проверка структуры доказательства
        for proof_node in proof:
            assert "hash" in proof_node
            assert "position" in proof_node
            assert proof_node["position"] in ["left", "right"]
            assert len(proof_node["hash"]) == 64
    
    def test_generate_proof_nonexistent_voter(self):
        """Тест генерации доказательства для несуществующего избирателя"""
        voters = [{"id": "voter1", "public_key": "key1"}]
        tree = MerkleTree(voters)
        
        with pytest.raises(ValueError, match="Избиратель nonexistent не найден в дереве"):
            tree.generate_proof("nonexistent")
    
    def test_verify_proof(self):
        """Тест верификации доказательства"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"},
            {"id": "voter3", "public_key": "key3"}
        ]
        
        tree = MerkleTree(voters)
        root_hash = tree.get_root_hash()
        
        # Генерация и верификация доказательства
        voter_data = voters[0]
        proof = tree.generate_proof("voter1")
        
        assert tree.verify_proof(voter_data, proof, root_hash) == True
    
    def test_verify_proof_invalid(self):
        """Тест верификации неверного доказательства"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"}
        ]
        
        tree = MerkleTree(voters)
        root_hash = tree.get_root_hash()
        
        # Неверное доказательство
        invalid_proof = [{"hash": "0" * 64, "position": "left"}]
        voter_data = voters[0]
        
        assert tree.verify_proof(voter_data, invalid_proof, root_hash) == False
    
    def test_verify_proof_wrong_voter_data(self):
        """Тест верификации с неверными данными избирателя"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"}
        ]
        
        tree = MerkleTree(voters)
        root_hash = tree.get_root_hash()
        
        proof = tree.generate_proof("voter1")
        wrong_voter_data = {"id": "voter1", "public_key": "wrong_key"}
        
        assert tree.verify_proof(wrong_voter_data, proof, root_hash) == False
    
    def test_tree_consistency(self):
        """Тест консистентности дерева"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"},
            {"id": "voter3", "public_key": "key3"},
            {"id": "voter4", "public_key": "key4"},
            {"id": "voter5", "public_key": "key5"}
        ]
        
        # Создание дерева несколько раз
        tree1 = MerkleTree(voters)
        tree2 = MerkleTree(voters)
        
        # Корни должны быть одинаковыми
        assert tree1.get_root_hash() == tree2.get_root_hash()
        
        # Доказательства должны быть одинаковыми
        proof1 = tree1.generate_proof("voter1")
        proof2 = tree2.generate_proof("voter1")
        
        assert proof1 == proof2
    
    def test_tree_serialization(self):
        """Тест сериализации дерева"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"}
        ]
        
        tree = MerkleTree(voters)
        tree_dict = tree.to_dict()
        
        assert "root_hash" in tree_dict
        assert "voter_count" in tree_dict
        assert "tree_depth" in tree_dict
        assert "voters" in tree_dict
        
        assert tree_dict["root_hash"] == tree.get_root_hash()
        assert tree_dict["voter_count"] == tree.get_voter_count()
        assert tree_dict["voters"] == voters
    
    def test_tree_deserialization(self):
        """Тест десериализации дерева"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"}
        ]
        
        original_tree = MerkleTree(voters)
        tree_dict = original_tree.to_dict()
        
        # Создание нового дерева из словаря
        restored_tree = MerkleTree.from_dict(tree_dict)
        
        assert restored_tree.get_root_hash() == original_tree.get_root_hash()
        assert restored_tree.get_voter_count() == original_tree.get_voter_count()
        assert restored_tree.get_tree_depth() == original_tree.get_tree_depth()


class TestMerkleTreeValidator:
    """Тесты для класса MerkleTreeValidator"""
    
    def test_validate_tree_structure(self):
        """Тест валидации структуры дерева"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"}
        ]
        
        tree = MerkleTree(voters)
        
        assert MerkleTreeValidator.validate_tree_structure(tree) == True
    
    def test_validate_proof_format(self):
        """Тест валидации формата доказательства"""
        valid_proof = [
            {"hash": "a" * 64, "position": "left"},
            {"hash": "b" * 64, "position": "right"}
        ]
        
        assert MerkleTreeValidator.validate_proof_format(valid_proof) == True
    
    def test_validate_proof_format_invalid_hash(self):
        """Тест валидации с неверным хешем"""
        invalid_proof = [
            {"hash": "short", "position": "left"}
        ]
        
        assert MerkleTreeValidator.validate_proof_format(invalid_proof) == False
    
    def test_validate_proof_format_invalid_position(self):
        """Тест валидации с неверной позицией"""
        invalid_proof = [
            {"hash": "a" * 64, "position": "invalid"}
        ]
        
        assert MerkleTreeValidator.validate_proof_format(invalid_proof) == False
    
    def test_validate_proof_format_missing_fields(self):
        """Тест валидации с отсутствующими полями"""
        invalid_proof = [
            {"hash": "a" * 64}  # Отсутствует position
        ]
        
        assert MerkleTreeValidator.validate_proof_format(invalid_proof) == False


class TestMerkleTreeIntegration:
    """Интеграционные тесты для Merkle-дерева"""
    
    def test_large_tree(self):
        """Тест с большим деревом"""
        # Создание 1000 избирателей
        voters = [
            {"id": f"voter{i}", "public_key": f"key{i}"}
            for i in range(1000)
        ]
        
        tree = MerkleTree(voters)
        
        assert tree.get_voter_count() == 1000
        assert tree.get_root_hash() is not None
        
        # Тест доказательства для случайного избирателя
        import random
        random_voter_id = f"voter{random.randint(0, 999)}"
        proof = tree.generate_proof(random_voter_id)
        
        assert len(proof) > 0
        
        # Верификация доказательства
        voter_data = {"id": random_voter_id, "public_key": f"key{random_voter_id[5:]}"}
        assert tree.verify_proof(voter_data, proof, tree.get_root_hash()) == True
    
    def test_tree_with_complex_voter_data(self):
        """Тест с сложными данными избирателей"""
        voters = [
            {
                "id": "voter1",
                "public_key": "key1",
                "name": "Иван Иванов",
                "email": "ivan@example.com",
                "metadata": {"role": "admin", "permissions": ["read", "write"]}
            },
            {
                "id": "voter2",
                "public_key": "key2",
                "name": "Петр Петров",
                "email": "petr@example.com",
                "metadata": {"role": "user", "permissions": ["read"]}
            }
        ]
        
        tree = MerkleTree(voters)
        
        # Проверка, что дерево создано корректно
        assert tree.get_voter_count() == 2
        
        # Генерация и верификация доказательства
        proof = tree.generate_proof("voter1")
        assert tree.verify_proof(voters[0], proof, tree.get_root_hash()) == True
    
    def test_tree_immutability(self):
        """Тест неизменяемости дерева"""
        voters = [
            {"id": "voter1", "public_key": "key1"},
            {"id": "voter2", "public_key": "key2"}
        ]
        
        tree = MerkleTree(voters)
        original_root = tree.get_root_hash()
        
        # Попытка изменения данных избирателей не должна влиять на дерево
        voters[0]["public_key"] = "modified_key"
        
        # Корень должен остаться неизменным
        assert tree.get_root_hash() == original_root
        
        # Но новое дерево с измененными данными должно иметь другой корень
        new_tree = MerkleTree(voters)
        assert new_tree.get_root_hash() != original_root


if __name__ == "__main__":
    pytest.main([__file__])
