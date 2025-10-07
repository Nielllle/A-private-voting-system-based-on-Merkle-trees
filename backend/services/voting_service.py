"""
Сервис для управления голосованием
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete, func
from sqlalchemy.orm import selectinload
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging

from models.voting import VotingSession, Vote, User
from services.merkle_service import MerkleService
from services.blockchain_service import BlockchainService
from core.logging_config import voting_logger


class VotingService:
    """Сервис для управления голосованием"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.merkle_service = MerkleService(db)
        self.blockchain_service = BlockchainService()
    
    async def create_voting_session(
        self,
        title: str,
        description: str,
        voters: List[Dict[str, Any]],
        start_time: datetime,
        end_time: datetime,
        reveal_time: datetime,
        created_by: int
    ) -> VotingSession:
        """Создание новой сессии голосования"""
        
        # Валидация временных параметров
        if start_time <= datetime.utcnow():
            raise ValueError("Время начала должно быть в будущем")
        
        if end_time <= start_time:
            raise ValueError("Время окончания должно быть после времени начала")
        
        if reveal_time <= end_time:
            raise ValueError("Время раскрытия должно быть после времени окончания")
        
        # Создание Merkle-дерева
        merkle_tree = await self.merkle_service.create_merkle_tree(voters)
        merkle_root = merkle_tree.get_root_hash()
        
        # Создание сессии в базе данных
        session = VotingSession(
            title=title,
            description=description,
            merkle_root=merkle_root,
            voters=voters,
            start_time=start_time,
            end_time=end_time,
            reveal_time=reveal_time,
            created_by=created_by,
            finalized=False
        )
        
        self.db.add(session)
        await self.db.commit()
        await self.db.refresh(session)
        
        # Создание сессии в блокчейне
        try:
            blockchain_session_id = await self.blockchain_service.create_voting_session(
                merkle_root=merkle_root,
                start_time=int(start_time.timestamp()),
                end_time=int(end_time.timestamp()),
                reveal_time=int(reveal_time.timestamp()),
                description=description
            )
            
            logging.info(f"Сессия создана в блокчейне с ID: {blockchain_session_id}")
        
        except Exception as e:
            logging.error(f"Ошибка создания сессии в блокчейне: {e}")
            # Не прерываем создание, так как основная функциональность работает
        
        voting_logger.merkle_tree_created(merkle_root, len(voters))
        
        return session
    
    async def get_voting_sessions(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> List[VotingSession]:
        """Получение списка сессий голосования"""
        
        query = select(VotingSession).offset(skip).limit(limit).order_by(VotingSession.created_at.desc())
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_voting_session(self, session_id: int) -> Optional[VotingSession]:
        """Получение конкретной сессии голосования"""
        
        query = select(VotingSession).where(VotingSession.id == session_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def cast_vote(
        self,
        session_id: int,
        voter_id: str,
        commitment: str,
        merkle_proof: List[Dict[str, str]]
    ) -> Vote:
        """Подача голоса"""
        
        # Получение сессии
        session = await self.get_voting_session(session_id)
        if not session:
            raise ValueError("Сессия голосования не найдена")
        
        # Проверка активности голосования
        if not self.is_voting_active(session):
            raise ValueError("Голосование неактивно")
        
        # Проверка, что пользователь не голосовал
        if await self.has_user_voted(session_id, voter_id):
            raise ValueError("Пользователь уже проголосовал")
        
        # Проверка Merkle-доказательства
        if not await self.merkle_service.verify_voter_proof(
            voter_id=voter_id,
            proof=merkle_proof,
            root=session.merkle_root
        ):
            raise ValueError("Неверное Merkle-доказательство")
        
        # Создание голоса
        vote = Vote(
            session_id=session_id,
            voter_id=voter_id,
            commitment=commitment,
            merkle_proof=merkle_proof,
            revealed=False
        )
        
        self.db.add(vote)
        await self.db.commit()
        await self.db.refresh(vote)
        
        # Отправка в блокчейн
        try:
            await self.blockchain_service.cast_vote(
                session_id=session_id,
                voter_address=voter_id,
                commitment=commitment,
                merkle_proof=merkle_proof
            )
        except Exception as e:
            logging.error(f"Ошибка отправки голоса в блокчейн: {e}")
        
        return vote
    
    async def reveal_vote(
        self,
        session_id: int,
        voter_id: str,
        choice: str,
        nonce: str
    ) -> Optional[Vote]:
        """Раскрытие голоса"""
        
        # Получение сессии
        session = await self.get_voting_session(session_id)
        if not session:
            raise ValueError("Сессия голосования не найдена")
        
        # Проверка активности раскрытия
        if not self.is_reveal_active(session):
            raise ValueError("Раскрытие голосов неактивно")
        
        # Получение голоса
        vote = await self.get_user_vote(session_id, voter_id)
        if not vote:
            raise ValueError("Голос не найден")
        
        if vote.revealed:
            raise ValueError("Голос уже раскрыт")
        
        # Проверка обязательства
        if not self._verify_commitment(choice, nonce, vote.commitment):
            return None
        
        # Обновление голоса
        vote.choice = choice
        vote.nonce = nonce
        vote.revealed = True
        
        await self.db.commit()
        await self.db.refresh(vote)
        
        # Отправка в блокчейн
        try:
            await self.blockchain_service.reveal_vote(
                session_id=session_id,
                voter_address=voter_id,
                choice=choice,
                nonce=nonce
            )
        except Exception as e:
            logging.error(f"Ошибка отправки раскрытия в блокчейн: {e}")
        
        return vote
    
    async def get_user_vote(self, session_id: int, voter_id: str) -> Optional[Vote]:
        """Получение голоса пользователя"""
        
        query = select(Vote).where(
            Vote.session_id == session_id,
            Vote.voter_id == voter_id
        )
        result = await self.db.execute(query)
        return result.scalar_one_or_none()
    
    async def has_user_voted(self, session_id: int, voter_id: str) -> bool:
        """Проверка, голосовал ли пользователь"""
        
        vote = await self.get_user_vote(session_id, voter_id)
        return vote is not None
    
    async def get_voting_results(self, session_id: int) -> Dict[str, int]:
        """Получение результатов голосования"""
        
        # Подсчет голосов
        yes_query = select(func.count(Vote.id)).where(
            Vote.session_id == session_id,
            Vote.choice == "yes",
            Vote.revealed == True
        )
        
        no_query = select(func.count(Vote.id)).where(
            Vote.session_id == session_id,
            Vote.choice == "no",
            Vote.revealed == True
        )
        
        total_query = select(func.count(Vote.id)).where(
            Vote.session_id == session_id
        )
        
        yes_result = await self.db.execute(yes_query)
        no_result = await self.db.execute(no_query)
        total_result = await self.db.execute(total_query)
        
        return {
            "yes_votes": yes_result.scalar(),
            "no_votes": no_result.scalar(),
            "total_votes": total_result.scalar()
        }
    
    async def finalize_voting(self, session_id: int) -> bool:
        """Завершение голосования"""
        
        session = await self.get_voting_session(session_id)
        if not session:
            raise ValueError("Сессия голосования не найдена")
        
        if session.finalized:
            raise ValueError("Голосование уже завершено")
        
        # Обновление статуса
        session.finalized = True
        await self.db.commit()
        
        # Завершение в блокчейне
        try:
            await self.blockchain_service.finalize_voting(session_id)
        except Exception as e:
            logging.error(f"Ошибка завершения в блокчейне: {e}")
        
        return True
    
    def is_voting_active(self, session: VotingSession) -> bool:
        """Проверка активности голосования"""
        now = datetime.utcnow()
        return session.start_time <= now <= session.end_time
    
    def is_reveal_active(self, session: VotingSession) -> bool:
        """Проверка активности раскрытия голосов"""
        now = datetime.utcnow()
        return now >= session.reveal_time and not session.finalized
    
    def _verify_commitment(self, choice: str, nonce: str, commitment: str) -> bool:
        """Проверка обязательства по голосу"""
        from merkle.utils.hash_utils import sha256_hash
        
        commitment_data = f"{choice}:{nonce}"
        expected_commitment = sha256_hash(commitment_data)
        
        return expected_commitment == commitment
    
    async def get_session_statistics(self, session_id: int) -> Dict[str, Any]:
        """Получение статистики сессии"""
        
        session = await self.get_voting_session(session_id)
        if not session:
            raise ValueError("Сессия голосования не найдена")
        
        # Количество зарегистрированных избирателей
        registered_voters = len(session.voters)
        
        # Количество поданных голосов
        votes_cast_query = select(func.count(Vote.id)).where(Vote.session_id == session_id)
        votes_cast_result = await self.db.execute(votes_cast_query)
        votes_cast = votes_cast_result.scalar()
        
        # Количество раскрытых голосов
        votes_revealed_query = select(func.count(Vote.id)).where(
            Vote.session_id == session_id,
            Vote.revealed == True
        )
        votes_revealed_result = await self.db.execute(votes_revealed_query)
        votes_revealed = votes_revealed_result.scalar()
        
        # Вычисление процентов
        participation_rate = (votes_cast / registered_voters * 100) if registered_voters > 0 else 0
        reveal_rate = (votes_revealed / votes_cast * 100) if votes_cast > 0 else 0
        
        return {
            "registered_voters": registered_voters,
            "votes_cast": votes_cast,
            "votes_revealed": votes_revealed,
            "participation_rate": round(participation_rate, 2),
            "reveal_rate": round(reveal_rate, 2)
        }
