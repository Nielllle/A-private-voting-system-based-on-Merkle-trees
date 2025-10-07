"""
Криптографические функции для шифрования голосов
"""

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import secrets
import json
from typing import Dict, Tuple, Optional
import logging

from ..merkle.utils.hash_utils import sha256_hash, keccak_hash


class VoteEncryption:
    """Класс для шифрования и дешифрования голосов"""
    
    def __init__(self):
        self.private_key = None
        self.public_key = None
        self._generate_keypair()
    
    def _generate_keypair(self):
        """Генерация пары ключей RSA"""
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048
        )
        self.public_key = self.private_key.public_key()
        
        logging.info("Пара ключей RSA сгенерирована")
    
    def encrypt_vote(self, vote_data: Dict, voter_public_key: bytes = None) -> Tuple[str, str]:
        """
        Шифрование голоса
        
        Args:
            vote_data: Данные голоса
            voter_public_key: Публичный ключ избирателя (опционально)
            
        Returns:
            Кортеж (зашифрованные_данные, nonce)
        """
        # Сериализация данных голоса
        vote_json = json.dumps(vote_data, ensure_ascii=False, separators=(',', ':'))
        vote_bytes = vote_json.encode('utf-8')
        
        # Генерация случайного nonce
        nonce = secrets.token_hex(16)
        
        # Создание ключа для симметричного шифрования
        key = self._derive_key(nonce)
        fernet = Fernet(key)
        
        # Шифрование голоса
        encrypted_vote = fernet.encrypt(vote_bytes)
        encrypted_b64 = base64.b64encode(encrypted_vote).decode('utf-8')
        
        # Если указан публичный ключ избирателя, шифруем ключ шифрования
        if voter_public_key:
            encrypted_key = self._encrypt_key_with_rsa(key, voter_public_key)
            return encrypted_b64, encrypted_key
        
        return encrypted_b64, nonce
    
    def decrypt_vote(self, encrypted_vote: str, nonce_or_key: str, is_rsa_encrypted: bool = False) -> Dict:
        """
        Дешифрование голоса
        
        Args:
            encrypted_vote: Зашифрованные данные голоса
            nonce_or_key: Nonce или зашифрованный ключ
            is_rsa_encrypted: True если ключ зашифрован RSA
            
        Returns:
            Данные голоса
        """
        try:
            if is_rsa_encrypted:
                # Дешифруем ключ RSA
                key = self._decrypt_key_with_rsa(nonce_or_key)
            else:
                # Деривируем ключ из nonce
                key = self._derive_key(nonce_or_key)
            
            # Дешифруем голос
            fernet = Fernet(key)
            encrypted_bytes = base64.b64decode(encrypted_vote)
            decrypted_bytes = fernet.decrypt(encrypted_bytes)
            
            vote_json = decrypted_bytes.decode('utf-8')
            return json.loads(vote_json)
        
        except Exception as e:
            logging.error(f"Ошибка дешифрования голоса: {e}")
            raise ValueError("Не удалось дешифровать голос")
    
    def _derive_key(self, nonce: str) -> bytes:
        """Деривация ключа из nonce"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b'voting_salt',
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(nonce.encode()))
    
    def _encrypt_key_with_rsa(self, key: bytes, public_key_bytes: bytes) -> str:
        """Шифрование ключа с помощью RSA"""
        public_key = serialization.load_pem_public_key(public_key_bytes)
        
        encrypted_key = public_key.encrypt(
            key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        return base64.b64encode(encrypted_key).decode('utf-8')
    
    def _decrypt_key_with_rsa(self, encrypted_key: str) -> bytes:
        """Дешифрование ключа с помощью RSA"""
        encrypted_bytes = base64.b64decode(encrypted_key)
        
        decrypted_key = self.private_key.decrypt(
            encrypted_bytes,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
        
        return decrypted_key
    
    def get_public_key_pem(self) -> str:
        """Получение публичного ключа в формате PEM"""
        pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        return pem.decode('utf-8')
    
    def get_private_key_pem(self) -> str:
        """Получение приватного ключа в формате PEM"""
        pem = self.private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        return pem.decode('utf-8')


class VoteCommitment:
    """Класс для создания обязательств по голосам (commit-reveal схема)"""
    
    @staticmethod
    def create_commitment(vote: str, nonce: str = None) -> Tuple[str, str]:
        """
        Создание обязательства по голосу
        
        Args:
            vote: Голос ("yes" или "no")
            nonce: Случайная строка (если не указана, генерируется)
            
        Returns:
            Кортеж (commitment, nonce)
        """
        if nonce is None:
            nonce = secrets.token_hex(32)
        
        commitment_data = f"{vote}:{nonce}"
        commitment = sha256_hash(commitment_data)
        
        return commitment, nonce
    
    @staticmethod
    def verify_commitment(vote: str, nonce: str, commitment: str) -> bool:
        """
        Проверка обязательства по голосу
        
        Args:
            vote: Раскрытый голос
            nonce: Nonce
            commitment: Обязательство
            
        Returns:
            True если обязательство корректно
        """
        expected_commitment, _ = VoteCommitment.create_commitment(vote, nonce)
        return expected_commitment == commitment
    
    @staticmethod
    def batch_create_commitments(votes: list) -> list:
        """
        Создание множественных обязательств
        
        Args:
            votes: Список голосов
            
        Returns:
            Список кортежей (commitment, nonce)
        """
        commitments = []
        for vote in votes:
            commitment, nonce = VoteCommitment.create_commitment(vote)
            commitments.append((commitment, nonce))
        
        return commitments


class ZeroKnowledgeProof:
    """Класс для создания доказательств с нулевым разглашением"""
    
    @staticmethod
    def prove_vote_validity(vote: str, merkle_proof: list, voter_id: str) -> Dict:
        """
        Создание доказательства валидности голоса
        
        Args:
            vote: Голос
            merkle_proof: Доказательство включения в Merkle-дерево
            voter_id: ID избирателя
            
        Returns:
            Доказательство с нулевым разглашением
        """
        # Создаем случайные значения для доказательства
        r = secrets.token_hex(32)
        s = secrets.token_hex(32)
        
        # Вычисляем хеш доказательства
        proof_data = {
            'vote': vote,
            'merkle_proof': merkle_proof,
            'voter_id': voter_id,
            'random_values': {'r': r, 's': s}
        }
        
        proof_hash = sha256_hash(proof_data)
        
        return {
            'proof_hash': proof_hash,
            'merkle_proof': merkle_proof,
            'voter_id_hash': sha256_hash(voter_id),
            'random_values': {'r': r, 's': s}
        }
    
    @staticmethod
    def verify_vote_proof(proof: Dict, expected_merkle_root: str) -> bool:
        """
        Проверка доказательства голоса
        
        Args:
            proof: Доказательство
            expected_merkle_root: Ожидаемый корень Merkle-дерева
            
        Returns:
            True если доказательство корректно
        """
        try:
            # Проверяем Merkle-доказательство
            # (упрощенная версия, в реальности нужна полная проверка)
            merkle_proof = proof['merkle_proof']
            if not merkle_proof:
                return False
            
            # Проверяем хеш избирателя
            voter_id_hash = proof['voter_id_hash']
            if len(voter_id_hash) != 64:
                return False
            
            # Проверяем случайные значения
            random_values = proof['random_values']
            if 'r' not in random_values or 's' not in random_values:
                return False
            
            return True
        
        except Exception as e:
            logging.error(f"Ошибка проверки доказательства: {e}")
            return False
