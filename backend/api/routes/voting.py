"""
API роуты для голосования
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Dict, Optional
import logging

from core.database import get_db, get_redis
from core.auth import get_current_user
from models.voting import VoteCreate, VoteResponse, VotingSessionCreate, VotingSessionResponse
from services.voting_service import VotingService
from services.merkle_service import MerkleService
from core.logging_config import voting_logger

router = APIRouter()


@router.post("/sessions", response_model=VotingSessionResponse)
async def create_voting_session(
    session_data: VotingSessionCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Создание новой сессии голосования"""
    try:
        # Проверяем права администратора
        if not current_user.get("is_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для создания сессии голосования"
            )
        
        voting_service = VotingService(db)
        
        # Создаем сессию голосования
        session = await voting_service.create_voting_session(
            title=session_data.title,
            description=session_data.description,
            voters=session_data.voters,
            start_time=session_data.start_time,
            end_time=session_data.end_time,
            reveal_time=session_data.reveal_time,
            created_by=current_user["user_id"]
        )
        
        voting_logger.merkle_tree_created(
            tree_root=session.merkle_root,
            voters_count=len(session_data.voters)
        )
        
        return VotingSessionResponse.from_orm(session)
    
    except Exception as e:
        logging.error(f"Ошибка создания сессии голосования: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка создания сессии голосования"
        )


@router.get("/sessions", response_model=List[VotingSessionResponse])
async def get_voting_sessions(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Получение списка сессий голосования"""
    try:
        voting_service = VotingService(db)
        sessions = await voting_service.get_voting_sessions(skip=skip, limit=limit)
        
        return [VotingSessionResponse.from_orm(session) for session in sessions]
    
    except Exception as e:
        logging.error(f"Ошибка получения сессий голосования: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка получения сессий голосования"
        )


@router.get("/sessions/{session_id}", response_model=VotingSessionResponse)
async def get_voting_session(
    session_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Получение конкретной сессии голосования"""
    try:
        voting_service = VotingService(db)
        session = await voting_service.get_voting_session(session_id)
        
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Сессия голосования не найдена"
            )
        
        return VotingSessionResponse.from_orm(session)
    
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Ошибка получения сессии голосования: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка получения сессии голосования"
        )


@router.post("/sessions/{session_id}/vote", response_model=VoteResponse)
async def cast_vote(
    session_id: int,
    vote_data: VoteCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis)
):
    """Подача голоса"""
    try:
        voting_service = VotingService(db)
        merkle_service = MerkleService(db)
        
        # Проверяем, что сессия существует и активна
        session = await voting_service.get_voting_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Сессия голосования не найдена"
            )
        
        if not voting_service.is_voting_active(session):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Голосование неактивно"
            )
        
        # Проверяем, что пользователь не голосовал
        if await voting_service.has_user_voted(session_id, current_user["user_id"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Пользователь уже проголосовал"
            )
        
        # Проверяем Merkle-доказательство
        if not await merkle_service.verify_voter_proof(
            voter_id=current_user["user_id"],
            proof=vote_data.merkle_proof,
            root=session.merkle_root
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Неверное Merkle-доказательство"
            )
        
        # Создаем голос
        vote = await voting_service.cast_vote(
            session_id=session_id,
            voter_id=current_user["user_id"],
            commitment=vote_data.commitment,
            merkle_proof=vote_data.merkle_proof
        )
        
        voting_logger.vote_cast(
            voter_id=current_user["user_id"],
            vote_id=str(vote.id),
            choice="зашифровано"
        )
        
        return VoteResponse.from_orm(vote)
    
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Ошибка подачи голоса: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка подачи голоса"
        )


@router.post("/sessions/{session_id}/reveal")
async def reveal_vote(
    session_id: int,
    choice: str,
    nonce: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Раскрытие голоса"""
    try:
        voting_service = VotingService(db)
        
        # Проверяем, что сессия существует
        session = await voting_service.get_voting_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Сессия голосования не найдена"
            )
        
        if not voting_service.is_reveal_active(session):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Раскрытие голосов неактивно"
            )
        
        # Раскрываем голос
        vote = await voting_service.reveal_vote(
            session_id=session_id,
            voter_id=current_user["user_id"],
            choice=choice,
            nonce=nonce
        )
        
        if vote:
            voting_logger.vote_verified(
                voter_id=current_user["user_id"],
                vote_id=str(vote.id),
                verified=True
            )
            
            return {"message": "Голос успешно раскрыт", "vote_id": vote.id}
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Неверное раскрытие голоса"
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Ошибка раскрытия голоса: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка раскрытия голоса"
        )


@router.get("/sessions/{session_id}/results")
async def get_voting_results(
    session_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Получение результатов голосования"""
    try:
        voting_service = VotingService(db)
        
        # Проверяем, что сессия существует
        session = await voting_service.get_voting_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Сессия голосования не найдена"
            )
        
        results = await voting_service.get_voting_results(session_id)
        
        return {
            "session_id": session_id,
            "total_votes": results["total_votes"],
            "yes_votes": results["yes_votes"],
            "no_votes": results["no_votes"],
            "finalized": session.finalized,
            "merkle_root": session.merkle_root
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Ошибка получения результатов: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка получения результатов"
        )


@router.post("/sessions/{session_id}/finalize")
async def finalize_voting(
    session_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Завершение голосования"""
    try:
        # Проверяем права администратора
        if not current_user.get("is_admin"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав для завершения голосования"
            )
        
        voting_service = VotingService(db)
        
        # Проверяем, что сессия существует
        session = await voting_service.get_voting_session(session_id)
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Сессия голосования не найдена"
            )
        
        # Завершаем голосование
        await voting_service.finalize_voting(session_id)
        
        return {"message": "Голосование успешно завершено"}
    
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Ошибка завершения голосования: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Ошибка завершения голосования"
        )
