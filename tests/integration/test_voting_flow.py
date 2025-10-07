"""
Интеграционные тесты для полного процесса голосования
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import AsyncSessionLocal
from backend.services.voting_service import VotingService
from backend.services.merkle_service import MerkleService
from backend.services.blockchain_service import BlockchainService
from backend.models.voting import VotingSession, Vote, User
from backend.merkle.tree.merkle_tree import MerkleTree


class TestVotingFlow:
    """Интеграционные тесты для процесса голосования"""
    
    @pytest.fixture
    async def db_session(self):
        """Фикстура для сессии базы данных"""
        async with AsyncSessionLocal() as session:
            yield session
    
    @pytest.fixture
    async def sample_voters(self):
        """Фикстура с тестовыми избирателями"""
        return [
            {"id": "voter1", "public_key": "key1", "name": "Иван Иванов"},
            {"id": "voter2", "public_key": "key2", "name": "Петр Петров"},
            {"id": "voter3", "public_key": "key3", "name": "Мария Сидорова"},
            {"id": "voter4", "public_key": "key4", "name": "Анна Козлова"}
        ]
    
    @pytest.fixture
    async def voting_times(self):
        """Фикстура с временными параметрами голосования"""
        now = datetime.utcnow()
        return {
            "start_time": now + timedelta(minutes=1),
            "end_time": now + timedelta(minutes=10),
            "reveal_time": now + timedelta(minutes=15)
        }
    
    @pytest.mark.asyncio
    async def test_create_voting_session(self, db_session: AsyncSession, sample_voters: List[Dict], voting_times: Dict):
        """Тест создания сессии голосования"""
        voting_service = VotingService(db_session)
        
        # Создание сессии
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание тестового голосования",
            voters=sample_voters,
            start_time=voting_times["start_time"],
            end_time=voting_times["end_time"],
            reveal_time=voting_times["reveal_time"],
            created_by=1
        )
        
        # Проверки
        assert session is not None
        assert session.title == "Тестовое голосование"
        assert session.merkle_root is not None
        assert len(session.merkle_root) == 64
        assert len(session.voters) == 4
        assert session.finalized == False
        
        # Проверка Merkle-дерева
        merkle_service = MerkleService(db_session)
        tree = await merkle_service.get_merkle_tree(session.merkle_root)
        assert tree is not None
        assert tree.get_voter_count() == 4
    
    @pytest.mark.asyncio
    async def test_cast_vote(self, db_session: AsyncSession, sample_voters: List[Dict], voting_times: Dict):
        """Тест подачи голоса"""
        voting_service = VotingService(db_session)
        
        # Создание сессии (уже в прошлом для тестирования)
        past_time = datetime.utcnow() - timedelta(hours=1)
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание",
            voters=sample_voters,
            start_time=past_time,
            end_time=past_time + timedelta(minutes=10),
            reveal_time=past_time + timedelta(minutes=15),
            created_by=1
        )
        
        # Подготовка данных для голоса
        from backend.crypto.vote_encryption import VoteCommitment
        commitment, nonce = VoteCommitment.create_commitment("yes")
        
        # Получение Merkle-доказательства
        merkle_service = MerkleService(db_session)
        proof = await merkle_service.generate_voter_proof(session.merkle_root, "voter1")
        
        # Подача голоса
        vote = await voting_service.cast_vote(
            session_id=session.id,
            voter_id="voter1",
            commitment=commitment,
            merkle_proof=proof
        )
        
        # Проверки
        assert vote is not None
        assert vote.voter_id == "voter1"
        assert vote.commitment == commitment
        assert vote.revealed == False
        assert vote.choice is None
    
    @pytest.mark.asyncio
    async def test_reveal_vote(self, db_session: AsyncSession, sample_voters: List[Dict]):
        """Тест раскрытия голоса"""
        voting_service = VotingService(db_session)
        
        # Создание сессии в состоянии раскрытия
        past_time = datetime.utcnow() - timedelta(hours=1)
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание",
            voters=sample_voters,
            start_time=past_time,
            end_time=past_time + timedelta(minutes=5),
            reveal_time=past_time + timedelta(minutes=10),
            created_by=1
        )
        
        # Создание голоса
        from backend.crypto.vote_encryption import VoteCommitment
        commitment, nonce = VoteCommitment.create_commitment("yes")
        
        merkle_service = MerkleService(db_session)
        proof = await merkle_service.generate_voter_proof(session.merkle_root, "voter1")
        
        vote = await voting_service.cast_vote(
            session_id=session.id,
            voter_id="voter1",
            commitment=commitment,
            merkle_proof=proof
        )
        
        # Раскрытие голоса
        revealed_vote = await voting_service.reveal_vote(
            session_id=session.id,
            voter_id="voter1",
            choice="yes",
            nonce=nonce
        )
        
        # Проверки
        assert revealed_vote is not None
        assert revealed_vote.choice == "yes"
        assert revealed_vote.nonce == nonce
        assert revealed_vote.revealed == True
    
    @pytest.mark.asyncio
    async def test_double_vote_prevention(self, db_session: AsyncSession, sample_voters: List[Dict]):
        """Тест предотвращения двойного голосования"""
        voting_service = VotingService(db_session)
        
        # Создание сессии
        past_time = datetime.utcnow() - timedelta(hours=1)
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание",
            voters=sample_voters,
            start_time=past_time,
            end_time=past_time + timedelta(minutes=10),
            reveal_time=past_time + timedelta(minutes=15),
            created_by=1
        )
        
        # Первый голос
        from backend.crypto.vote_encryption import VoteCommitment
        commitment1, nonce1 = VoteCommitment.create_commitment("yes")
        
        merkle_service = MerkleService(db_session)
        proof = await merkle_service.generate_voter_proof(session.merkle_root, "voter1")
        
        await voting_service.cast_vote(
            session_id=session.id,
            voter_id="voter1",
            commitment=commitment1,
            merkle_proof=proof
        )
        
        # Попытка второго голоса
        commitment2, nonce2 = VoteCommitment.create_commitment("no")
        
        with pytest.raises(ValueError, match="Пользователь уже проголосовал"):
            await voting_service.cast_vote(
                session_id=session.id,
                voter_id="voter1",
                commitment=commitment2,
                merkle_proof=proof
            )
    
    @pytest.mark.asyncio
    async def test_invalid_merkle_proof(self, db_session: AsyncSession, sample_voters: List[Dict]):
        """Тест с неверным Merkle-доказательством"""
        voting_service = VotingService(db_session)
        
        # Создание сессии
        past_time = datetime.utcnow() - timedelta(hours=1)
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание",
            voters=sample_voters,
            start_time=past_time,
            end_time=past_time + timedelta(minutes=10),
            reveal_time=past_time + timedelta(minutes=15),
            created_by=1
        )
        
        # Попытка голоса с неверным доказательством
        from backend.crypto.vote_encryption import VoteCommitment
        commitment, nonce = VoteCommitment.create_commitment("yes")
        
        invalid_proof = [{"hash": "0" * 64, "position": "left"}]
        
        with pytest.raises(ValueError, match="Неверное Merkle-доказательство"):
            await voting_service.cast_vote(
                session_id=session.id,
                voter_id="voter1",
                commitment=commitment,
                merkle_proof=invalid_proof
            )
    
    @pytest.mark.asyncio
    async def test_voting_results(self, db_session: AsyncSession, sample_voters: List[Dict]):
        """Тест подсчета результатов голосования"""
        voting_service = VotingService(db_session)
        
        # Создание сессии
        past_time = datetime.utcnow() - timedelta(hours=1)
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание",
            voters=sample_voters,
            start_time=past_time,
            end_time=past_time + timedelta(minutes=5),
            reveal_time=past_time + timedelta(minutes=10),
            created_by=1
        )
        
        # Голосование нескольких избирателей
        from backend.crypto.vote_encryption import VoteCommitment
        
        merkle_service = MerkleService(db_session)
        
        # Голос 1: "yes"
        commitment1, nonce1 = VoteCommitment.create_commitment("yes")
        proof1 = await merkle_service.generate_voter_proof(session.merkle_root, "voter1")
        
        await voting_service.cast_vote(
            session_id=session.id,
            voter_id="voter1",
            commitment=commitment1,
            merkle_proof=proof1
        )
        
        await voting_service.reveal_vote(
            session_id=session.id,
            voter_id="voter1",
            choice="yes",
            nonce=nonce1
        )
        
        # Голос 2: "no"
        commitment2, nonce2 = VoteCommitment.create_commitment("no")
        proof2 = await merkle_service.generate_voter_proof(session.merkle_root, "voter2")
        
        await voting_service.cast_vote(
            session_id=session.id,
            voter_id="voter2",
            commitment=commitment2,
            merkle_proof=proof2
        )
        
        await voting_service.reveal_vote(
            session_id=session.id,
            voter_id="voter2",
            choice="no",
            nonce=nonce2
        )
        
        # Получение результатов
        results = await voting_service.get_voting_results(session.id)
        
        # Проверки
        assert results["total_votes"] == 2
        assert results["yes_votes"] == 1
        assert results["no_votes"] == 1
    
    @pytest.mark.asyncio
    async def test_finalize_voting(self, db_session: AsyncSession, sample_voters: List[Dict]):
        """Тест завершения голосования"""
        voting_service = VotingService(db_session)
        
        # Создание сессии
        past_time = datetime.utcnow() - timedelta(hours=1)
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание",
            voters=sample_voters,
            start_time=past_time,
            end_time=past_time + timedelta(minutes=5),
            reveal_time=past_time + timedelta(minutes=10),
            created_by=1
        )
        
        # Завершение голосования
        result = await voting_service.finalize_voting(session.id)
        
        # Проверки
        assert result == True
        
        # Проверка, что сессия помечена как завершенная
        updated_session = await voting_service.get_voting_session(session.id)
        assert updated_session.finalized == True
    
    @pytest.mark.asyncio
    async def test_voting_timeline(self, db_session: AsyncSession, sample_voters: List[Dict]):
        """Тест временной линии голосования"""
        voting_service = VotingService(db_session)
        
        now = datetime.utcnow()
        
        # Создание сессии с разными временными этапами
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание",
            voters=sample_voters,
            start_time=now + timedelta(minutes=1),  # Начинается через минуту
            end_time=now + timedelta(minutes=10),   # Заканчивается через 10 минут
            reveal_time=now + timedelta(minutes=15), # Раскрытие через 15 минут
            created_by=1
        )
        
        # Проверка статусов на разных этапах
        assert not voting_service.is_voting_active(session)  # Еще не началось
        assert not voting_service.is_reveal_active(session)  # Раскрытие еще не началось
        
        # Изменение времени сессии для тестирования (в реальности это не делается)
        session.start_time = now - timedelta(minutes=1)
        session.end_time = now + timedelta(minutes=5)
        
        assert voting_service.is_voting_active(session)   # Активно
        assert not voting_service.is_reveal_active(session)  # Раскрытие еще не началось
        
        # Изменение времени для этапа раскрытия
        session.end_time = now - timedelta(minutes=1)
        session.reveal_time = now - timedelta(minutes=1)
        
        assert not voting_service.is_voting_active(session)  # Голосование закончено
        assert voting_service.is_reveal_active(session)     # Раскрытие активно


class TestVotingServiceEdgeCases:
    """Тесты граничных случаев для VotingService"""
    
    @pytest.fixture
    async def db_session(self):
        """Фикстура для сессии базы данных"""
        async with AsyncSessionLocal() as session:
            yield session
    
    @pytest.mark.asyncio
    async def test_nonexistent_session(self, db_session: AsyncSession):
        """Тест работы с несуществующей сессией"""
        voting_service = VotingService(db_session)
        
        # Попытка получить несуществующую сессию
        session = await voting_service.get_voting_session(99999)
        assert session is None
        
        # Попытка голосования в несуществующей сессии
        with pytest.raises(ValueError, match="Сессия голосования не найдена"):
            await voting_service.cast_vote(
                session_id=99999,
                voter_id="voter1",
                commitment="test_commitment",
                merkle_proof=[]
            )
    
    @pytest.mark.asyncio
    async def test_invalid_commitment_reveal(self, db_session: AsyncSession):
        """Тест раскрытия с неверным обязательством"""
        voting_service = VotingService(db_session)
        
        # Создание сессии
        past_time = datetime.utcnow() - timedelta(hours=1)
        session = await voting_service.create_voting_session(
            title="Тестовое голосование",
            description="Описание",
            voters=[{"id": "voter1", "public_key": "key1"}],
            start_time=past_time,
            end_time=past_time + timedelta(minutes=5),
            reveal_time=past_time + timedelta(minutes=10),
            created_by=1
        )
        
        # Создание голоса
        from backend.crypto.vote_encryption import VoteCommitment
        commitment, nonce = VoteCommitment.create_commitment("yes")
        
        merkle_service = MerkleService(db_session)
        proof = await merkle_service.generate_voter_proof(session.merkle_root, "voter1")
        
        await voting_service.cast_vote(
            session_id=session.id,
            voter_id="voter1",
            commitment=commitment,
            merkle_proof=proof
        )
        
        # Попытка раскрытия с неверным выбором
        result = await voting_service.reveal_vote(
            session_id=session.id,
            voter_id="voter1",
            choice="no",  # Неверный выбор
            nonce=nonce
        )
        
        assert result is None  # Должно вернуть None при неверном раскрытии


if __name__ == "__main__":
    pytest.main([__file__])
