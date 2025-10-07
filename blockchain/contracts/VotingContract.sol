// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/security/Pausable.sol";

/**
 * @title VotingContract
 * @dev Smart contract для приватного голосования с использованием Merkle-деревьев
 */
contract VotingContract is Ownable, ReentrancyGuard, Pausable {
    
    // Структуры данных
    struct Vote {
        bytes32 commitment;      // Обязательство по голосу
        bytes32 nonce;          // Nonce для раскрытия
        uint256 timestamp;      // Время подачи голоса
        bool revealed;          // Раскрыт ли голос
        string choice;          // Выбор (раскрывается позже)
    }
    
    struct VotingSession {
        bytes32 merkleRoot;     // Корень Merkle-дерева избирателей
        uint256 startTime;      // Время начала голосования
        uint256 endTime;        // Время окончания голосования
        uint256 revealTime;     // Время начала раскрытия голосов
        uint256 totalVotes;     // Общее количество голосов
        uint256 yesVotes;       // Количество голосов "За"
        uint256 noVotes;        // Количество голосов "Против"
        bool finalized;         // Завершено ли голосование
        string description;     // Описание голосования
    }
    
    // События
    event VotingSessionCreated(
        uint256 indexed sessionId,
        bytes32 merkleRoot,
        uint256 startTime,
        uint256 endTime,
        string description
    );
    
    event VoteCast(
        uint256 indexed sessionId,
        address indexed voter,
        bytes32 commitment,
        uint256 timestamp
    );
    
    event VoteRevealed(
        uint256 indexed sessionId,
        address indexed voter,
        string choice,
        bool valid
    );
    
    event VotingFinalized(
        uint256 indexed sessionId,
        uint256 yesVotes,
        uint256 noVotes,
        uint256 totalVotes
    );
    
    // Переменные состояния
    mapping(uint256 => VotingSession) public votingSessions;
    mapping(uint256 => mapping(address => Vote)) public votes;
    mapping(uint256 => mapping(address => bool)) public hasVoted;
    mapping(uint256 => mapping(address => bool)) public hasRevealed;
    
    uint256 public nextSessionId = 1;
    
    // Модификаторы
    modifier validSession(uint256 sessionId) {
        require(votingSessions[sessionId].merkleRoot != bytes32(0), "Сессия не существует");
        _;
    }
    
    modifier votingActive(uint256 sessionId) {
        require(
            block.timestamp >= votingSessions[sessionId].startTime &&
            block.timestamp <= votingSessions[sessionId].endTime,
            "Голосование неактивно"
        );
        _;
    }
    
    modifier revealActive(uint256 sessionId) {
        require(
            block.timestamp >= votingSessions[sessionId].revealTime &&
            !votingSessions[sessionId].finalized,
            "Раскрытие голосов неактивно"
        );
        _;
    }
    
    /**
     * @dev Создание новой сессии голосования
     * @param merkleRoot Корень Merkle-дерева избирателей
     * @param startTime Время начала голосования
     * @param endTime Время окончания голосования
     * @param revealTime Время начала раскрытия голосов
     * @param description Описание голосования
     */
    function createVotingSession(
        bytes32 merkleRoot,
        uint256 startTime,
        uint256 endTime,
        uint256 revealTime,
        string memory description
    ) external onlyOwner {
        require(startTime > block.timestamp, "Время начала должно быть в будущем");
        require(endTime > startTime, "Время окончания должно быть после начала");
        require(revealTime > endTime, "Время раскрытия должно быть после окончания");
        
        uint256 sessionId = nextSessionId++;
        
        votingSessions[sessionId] = VotingSession({
            merkleRoot: merkleRoot,
            startTime: startTime,
            endTime: endTime,
            revealTime: revealTime,
            totalVotes: 0,
            yesVotes: 0,
            noVotes: 0,
            finalized: false,
            description: description
        });
        
        emit VotingSessionCreated(
            sessionId,
            merkleRoot,
            startTime,
            endTime,
            description
        );
    }
    
    /**
     * @dev Подача голоса
     * @param sessionId ID сессии голосования
     * @param commitment Обязательство по голосу
     * @param merkleProof Доказательство включения в Merkle-дерево
     */
    function castVote(
        uint256 sessionId,
        bytes32 commitment,
        bytes32[] memory merkleProof
    ) external validSession(sessionId) votingActive(sessionId) nonReentrant {
        require(!hasVoted[sessionId][msg.sender], "Голос уже отдан");
        require(verifyMerkleProof(msg.sender, merkleProof, votingSessions[sessionId].merkleRoot), 
                "Неверное доказательство Merkle");
        
        votes[sessionId][msg.sender] = Vote({
            commitment: commitment,
            nonce: bytes32(0),
            timestamp: block.timestamp,
            revealed: false,
            choice: ""
        });
        
        hasVoted[sessionId][msg.sender] = true;
        votingSessions[sessionId].totalVotes++;
        
        emit VoteCast(sessionId, msg.sender, commitment, block.timestamp);
    }
    
    /**
     * @dev Раскрытие голоса
     * @param sessionId ID сессии голосования
     * @param choice Выбор ("yes" или "no")
     * @param nonce Nonce для проверки обязательства
     */
    function revealVote(
        uint256 sessionId,
        string memory choice,
        bytes32 nonce
    ) external validSession(sessionId) revealActive(sessionId) nonReentrant {
        require(hasVoted[sessionId][msg.sender], "Голос не был отдан");
        require(!hasRevealed[sessionId][msg.sender], "Голос уже раскрыт");
        require(
            keccak256(abi.encodePacked(choice, nonce)) == votes[sessionId][msg.sender].commitment,
            "Неверное раскрытие голоса"
        );
        require(
            keccak256(abi.encodePacked(choice)) == keccak256(abi.encodePacked("yes")) ||
            keccak256(abi.encodePacked(choice)) == keccak256(abi.encodePacked("no")),
            "Неверный выбор"
        );
        
        votes[sessionId][msg.sender].revealed = true;
        votes[sessionId][msg.sender].choice = choice;
        votes[sessionId][msg.sender].nonce = nonce;
        hasRevealed[sessionId][msg.sender] = true;
        
        if (keccak256(abi.encodePacked(choice)) == keccak256(abi.encodePacked("yes"))) {
            votingSessions[sessionId].yesVotes++;
        } else {
            votingSessions[sessionId].noVotes++;
        }
        
        emit VoteRevealed(sessionId, msg.sender, choice, true);
    }
    
    /**
     * @dev Завершение голосования
     * @param sessionId ID сессии голосования
     */
    function finalizeVoting(uint256 sessionId) external onlyOwner validSession(sessionId) {
        require(!votingSessions[sessionId].finalized, "Голосование уже завершено");
        require(block.timestamp > votingSessions[sessionId].revealTime, "Раскрытие еще не началось");
        
        votingSessions[sessionId].finalized = true;
        
        emit VotingFinalized(
            sessionId,
            votingSessions[sessionId].yesVotes,
            votingSessions[sessionId].noVotes,
            votingSessions[sessionId].totalVotes
        );
    }
    
    /**
     * @dev Проверка доказательства Merkle
     * @param voter Адрес избирателя
     * @param proof Доказательство включения
     * @param root Корень дерева
     * @return True если доказательство корректно
     */
    function verifyMerkleProof(
        address voter,
        bytes32[] memory proof,
        bytes32 root
    ) public pure returns (bool) {
        bytes32 leaf = keccak256(abi.encodePacked(voter));
        bytes32 computedHash = leaf;
        
        for (uint256 i = 0; i < proof.length; i++) {
            bytes32 proofElement = proof[i];
            
            if (computedHash <= proofElement) {
                computedHash = keccak256(abi.encodePacked(computedHash, proofElement));
            } else {
                computedHash = keccak256(abi.encodePacked(proofElement, computedHash));
            }
        }
        
        return computedHash == root;
    }
    
    /**
     * @dev Получение результатов голосования
     * @param sessionId ID сессии голосования
     * @return yesVotes Количество голосов "За"
     * @return noVotes Количество голосов "Против"
     * @return totalVotes Общее количество голосов
     * @return finalized Завершено ли голосование
     */
    function getResults(uint256 sessionId) external view validSession(sessionId) returns (
        uint256 yesVotes,
        uint256 noVotes,
        uint256 totalVotes,
        bool finalized
    ) {
        VotingSession memory session = votingSessions[sessionId];
        return (
            session.yesVotes,
            session.noVotes,
            session.totalVotes,
            session.finalized
        );
    }
    
    /**
     * @dev Получение информации о сессии голосования
     * @param sessionId ID сессии голосования
     * @return session Информация о сессии
     */
    function getVotingSession(uint256 sessionId) external view validSession(sessionId) returns (VotingSession memory) {
        return votingSessions[sessionId];
    }
    
    /**
     * @dev Проверка, проголосовал ли пользователь
     * @param sessionId ID сессии голосования
     * @param voter Адрес избирателя
     * @return voted Проголосовал ли пользователь
     */
    function hasUserVoted(uint256 sessionId, address voter) external view validSession(sessionId) returns (bool) {
        return hasVoted[sessionId][voter];
    }
    
    /**
     * @dev Экстренная остановка контракта (только владелец)
     */
    function emergencyPause() external onlyOwner {
        _pause();
    }
    
    /**
     * @dev Возобновление работы контракта (только владелец)
     */
    function emergencyUnpause() external onlyOwner {
        _unpause();
    }
}
