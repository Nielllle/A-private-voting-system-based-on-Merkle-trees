"""
Реализация Merkle-дерева для системы голосования
"""

import hashlib
import json
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

from ..utils.hash_utils import sha256_hash, keccak_hash


class NodeType(Enum):
    """Типы узлов Merkle-дерева"""
    LEAF = "leaf"
    INTERNAL = "internal"
    ROOT = "root"


@dataclass
class MerkleNode:
    """Узел Merkle-дерева"""
    hash_value: str
    left: Optional['MerkleNode'] = None
    right: Optional['MerkleNode'] = None
    parent: Optional['MerkleNode'] = None
    node_type: NodeType = NodeType.INTERNAL
    data: Optional[Dict] = None


class MerkleTree:
    """Merkle-дерево для системы голосования"""
    
    def __init__(self, voters: List[Dict]):
        """
        Инициализация Merkle-дерева
        
        Args:
            voters: Список избирателей с их данными
        """
        self.voters = voters
        self.nodes: List[MerkleNode] = []
        self.root: Optional[MerkleNode] = None
        self.voter_to_leaf: Dict[str, MerkleNode] = {}
        
        self._build_tree()
    
    def _build_tree(self):
        """Построение Merkle-дерева"""
        if not self.voters:
            raise ValueError("Список избирателей не может быть пустым")
        
        # Создание листовых узлов
        leaf_nodes = []
        for voter in self.voters:
            voter_data = self._serialize_voter(voter)
            hash_value = sha256_hash(voter_data)
            
            leaf_node = MerkleNode(
                hash_value=hash_value,
                node_type=NodeType.LEAF,
                data=voter
            )
            
            leaf_nodes.append(leaf_node)
            self.voter_to_leaf[voter['id']] = leaf_node
        
        # Построение дерева снизу вверх
        current_level = leaf_nodes
        
        while len(current_level) > 1:
            next_level = []
            
            # Обработка пар узлов
            for i in range(0, len(current_level), 2):
                left_node = current_level[i]
                right_node = current_level[i + 1] if i + 1 < len(current_level) else None
                
                # Создание родительского узла
                if right_node:
                    combined_hash = left_node.hash_value + right_node.hash_value
                    parent_hash = sha256_hash(combined_hash)
                else:
                    # Если узел один, просто копируем его хеш
                    parent_hash = left_node.hash_value
                
                parent_node = MerkleNode(
                    hash_value=parent_hash,
                    left=left_node,
                    right=right_node,
                    node_type=NodeType.ROOT if len(current_level) == 2 else NodeType.INTERNAL
                )
                
                left_node.parent = parent_node
                if right_node:
                    right_node.parent = parent_node
                
                next_level.append(parent_node)
            
            current_level = next_level
        
        self.root = current_level[0]
        self.root.node_type = NodeType.ROOT
        
        logging.info(f"Merkle-дерево построено с {len(self.voters)} избирателями")
        logging.info(f"Корень дерева: {self.root.hash_value}")
    
    def _serialize_voter(self, voter: Dict) -> str:
        """Сериализация данных избирателя"""
        # Сортируем ключи для детерминированности
        sorted_voter = dict(sorted(voter.items()))
        return json.dumps(sorted_voter, ensure_ascii=False, separators=(',', ':'))
    
    def get_root_hash(self) -> str:
        """Получение хеша корня дерева"""
        if not self.root:
            raise ValueError("Дерево не построено")
        return self.root.hash_value
    
    def generate_proof(self, voter_id: str) -> List[Dict]:
        """
        Генерация доказательства включения избирателя в дерево
        
        Args:
            voter_id: ID избирателя
            
        Returns:
            Список узлов для доказательства
        """
        if voter_id not in self.voter_to_leaf:
            raise ValueError(f"Избиратель {voter_id} не найден в дереве")
        
        leaf_node = self.voter_to_leaf[voter_id]
        proof = []
        current_node = leaf_node
        
        while current_node.parent:
            parent = current_node.parent
            sibling = parent.right if current_node == parent.left else parent.left
            
            if sibling:
                proof.append({
                    'hash': sibling.hash_value,
                    'position': 'right' if current_node == parent.left else 'left'
                })
            
            current_node = parent
        
        return proof
    
    def verify_proof(self, voter_data: Dict, proof: List[Dict], root_hash: str) -> bool:
        """
        Верификация доказательства включения
        
        Args:
            voter_data: Данные избирателя
            proof: Доказательство включения
            root_hash: Хеш корня дерева
            
        Returns:
            True если доказательство корректно
        """
        # Вычисляем хеш листового узла
        leaf_hash = sha256_hash(self._serialize_voter(voter_data))
        current_hash = leaf_hash
        
        # Поднимаемся по дереву, используя доказательство
        for proof_node in proof:
            if proof_node['position'] == 'left':
                combined = proof_node['hash'] + current_hash
            else:
                combined = current_hash + proof_node['hash']
            
            current_hash = sha256_hash(combined)
        
        return current_hash == root_hash
    
    def get_voter_count(self) -> int:
        """Получение количества избирателей"""
        return len(self.voters)
    
    def get_tree_depth(self) -> int:
        """Получение глубины дерева"""
        if not self.root:
            return 0
        
        depth = 0
        current = self.root
        
        while current.left:
            depth += 1
            current = current.left
        
        return depth
    
    def to_dict(self) -> Dict:
        """Сериализация дерева в словарь"""
        return {
            'root_hash': self.get_root_hash(),
            'voter_count': self.get_voter_count(),
            'tree_depth': self.get_tree_depth(),
            'voters': self.voters
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'MerkleTree':
        """Создание дерева из словаря"""
        tree = cls(data['voters'])
        return tree


class MerkleTreeValidator:
    """Валидатор для Merkle-деревьев"""
    
    @staticmethod
    def validate_tree_structure(tree: MerkleTree) -> bool:
        """Проверка структуры дерева"""
        try:
            # Проверяем, что корень существует
            if not tree.root:
                return False
            
            # Проверяем, что все избиратели имеют листовые узлы
            for voter in tree.voters:
                if voter['id'] not in tree.voter_to_leaf:
                    return False
            
            # Проверяем, что хеши корректны
            return tree._validate_hashes(tree.root)
        
        except Exception as e:
            logging.error(f"Ошибка валидации дерева: {e}")
            return False
    
    @staticmethod
    def validate_proof_format(proof: List[Dict]) -> bool:
        """Проверка формата доказательства"""
        for proof_node in proof:
            if 'hash' not in proof_node or 'position' not in proof_node:
                return False
            
            if proof_node['position'] not in ['left', 'right']:
                return False
            
            # Проверяем, что хеш корректный (64 символа hex)
            if len(proof_node['hash']) != 64:
                return False
        
        return True
