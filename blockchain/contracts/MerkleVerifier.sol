// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title MerkleVerifier
 * @dev Библиотека для проверки доказательств Merkle-деревьев
 */
library MerkleVerifier {
    
    /**
     * @dev Проверка доказательства включения в Merkle-дерево
     * @param leaf Листовой узел для проверки
     * @param proof Массив узлов для доказательства
     * @param root Корень Merkle-дерева
     * @return True если доказательство корректно
     */
    function verify(
        bytes32 leaf,
        bytes32[] memory proof,
        bytes32 root
    ) internal pure returns (bool) {
        return processProof(proof, leaf) == root;
    }
    
    /**
     * @dev Обработка доказательства Merkle
     * @param proof Массив узлов для доказательства
     * @param leaf Листовой узел
     * @return Вычисленный корень
     */
    function processProof(
        bytes32[] memory proof,
        bytes32 leaf
    ) internal pure returns (bytes32) {
        bytes32 computedHash = leaf;
        
        for (uint256 i = 0; i < proof.length; i++) {
            bytes32 proofElement = proof[i];
            
            if (computedHash <= proofElement) {
                // Текущий хеш меньше или равен элементу доказательства
                computedHash = keccak256(abi.encodePacked(computedHash, proofElement));
            } else {
                // Текущий хеш больше элемента доказательства
                computedHash = keccak256(abi.encodePacked(proofElement, computedHash));
            }
        }
        
        return computedHash;
    }
    
    /**
     * @dev Проверка множественных доказательств
     * @param leaves Массив листовых узлов
     * @param proofs Массив доказательств
     * @param root Корень дерева
     * @return True если все доказательства корректны
     */
    function verifyMultiple(
        bytes32[] memory leaves,
        bytes32[][] memory proofs,
        bytes32 root
    ) internal pure returns (bool) {
        require(leaves.length == proofs.length, "Количество листьев и доказательств должно совпадать");
        
        for (uint256 i = 0; i < leaves.length; i++) {
            if (!verify(leaves[i], proofs[i], root)) {
                return false;
            }
        }
        
        return true;
    }
    
    /**
     * @dev Проверка доказательства с пользовательскими данными
     * @param data Данные для хеширования
     * @param proof Доказательство
     * @param root Корень дерева
     * @return True если доказательство корректно
     */
    function verifyData(
        bytes memory data,
        bytes32[] memory proof,
        bytes32 root
    ) internal pure returns (bool) {
        bytes32 leaf = keccak256(data);
        return verify(leaf, proof, root);
    }
    
    /**
     * @dev Проверка доказательства для адреса
     * @param account Адрес для проверки
     * @param proof Доказательство
     * @param root Корень дерева
     * @return True если доказательство корректно
     */
    function verifyAddress(
        address account,
        bytes32[] memory proof,
        bytes32 root
    ) internal pure returns (bool) {
        bytes32 leaf = keccak256(abi.encodePacked(account));
        return verify(leaf, proof, root);
    }
    
    /**
     * @dev Проверка доказательства для строки
     * @param data Строка для проверки
     * @param proof Доказательство
     * @param root Корень дерева
     * @return True если доказательство корректно
     */
    function verifyString(
        string memory data,
        bytes32[] memory proof,
        bytes32 root
    ) internal pure returns (bool) {
        bytes32 leaf = keccak256(abi.encodePacked(data));
        return verify(leaf, proof, root);
    }
    
    /**
     * @dev Проверка доказательства для структуры избирателя
     * @param voterId ID избирателя
     * @param publicKey Публичный ключ избирателя
     * @param proof Доказательство
     * @param root Корень дерева
     * @return True если доказательство корректно
     */
    function verifyVoter(
        string memory voterId,
        bytes memory publicKey,
        bytes32[] memory proof,
        bytes32 root
    ) internal pure returns (bool) {
        bytes32 leaf = keccak256(abi.encodePacked(voterId, publicKey));
        return verify(leaf, proof, root);
    }
}
