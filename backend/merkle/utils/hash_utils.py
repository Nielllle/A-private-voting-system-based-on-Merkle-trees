"""
Утилиты для работы с хешированием
"""

import hashlib
from Crypto.Hash import keccak
from typing import Union, List
import json


def sha256_hash(data: Union[str, bytes, dict, list]) -> str:
    """
    Вычисление SHA-256 хеша
    
    Args:
        data: Данные для хеширования
        
    Returns:
        Hex-строка хеша
    """
    if isinstance(data, (dict, list)):
        data = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    return hashlib.sha256(data).hexdigest()


def keccak_hash(data: Union[str, bytes, dict, list]) -> str:
    """
    Вычисление Keccak-256 хеша (совместимость с Ethereum)
    
    Args:
        data: Данные для хеширования
        
    Returns:
        Hex-строка хеша
    """
    if isinstance(data, (dict, list)):
        data = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    k = keccak.new(digest_bits=256)
    k.update(data)
    return k.hexdigest()


def double_hash(data: Union[str, bytes, dict, list]) -> str:
    """
    Двойное хеширование для дополнительной безопасности
    
    Args:
        data: Данные для хеширования
        
    Returns:
        Hex-строка двойного хеша
    """
    first_hash = sha256_hash(data)
    return sha256_hash(first_hash)


def merkle_root_hash(hashes: List[str]) -> str:
    """
    Вычисление корня Merkle-дерева из списка хешей
    
    Args:
        hashes: Список хешей
        
    Returns:
        Хеш корня дерева
    """
    if not hashes:
        return ""
    
    if len(hashes) == 1:
        return hashes[0]
    
    # Дополняем до четного количества
    if len(hashes) % 2 == 1:
        hashes.append(hashes[-1])
    
    next_level = []
    for i in range(0, len(hashes), 2):
        combined = hashes[i] + hashes[i + 1]
        next_level.append(sha256_hash(combined))
    
    return merkle_root_hash(next_level)


def hmac_hash(key: str, data: Union[str, bytes, dict, list]) -> str:
    """
    Вычисление HMAC-SHA256
    
    Args:
        key: Ключ для HMAC
        data: Данные для хеширования
        
    Returns:
        Hex-строка HMAC
    """
    if isinstance(data, (dict, list)):
        data = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    key_bytes = key.encode('utf-8')
    return hashlib.sha256(key_bytes + data).hexdigest()


def verify_hash(data: Union[str, bytes, dict, list], expected_hash: str) -> bool:
    """
    Проверка соответствия данных ожидаемому хешу
    
    Args:
        data: Данные для проверки
        expected_hash: Ожидаемый хеш
        
    Returns:
        True если хеши совпадают
    """
    actual_hash = sha256_hash(data)
    return actual_hash == expected_hash


def hash_with_salt(data: Union[str, bytes, dict, list], salt: str) -> str:
    """
    Хеширование с солью
    
    Args:
        data: Данные для хеширования
        salt: Соль
        
    Returns:
        Hex-строка хеша с солью
    """
    if isinstance(data, (dict, list)):
        data = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    
    if isinstance(data, str):
        data = data.encode('utf-8')
    
    salt_bytes = salt.encode('utf-8')
    combined = salt_bytes + data
    return hashlib.sha256(combined).hexdigest()
