"""
Модели данных для системы голосования
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

Base = declarative_base()


# SQLAlchemy модели
class VotingSession(Base):
    """Модель сессии голосования"""
    __tablename__ = "voting_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    merkle_root = Column(String(64), nullable=False, unique=True)
    voters = Column(JSON, nullable=False)  # Список избирателей
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    reveal_time = Column(DateTime, nullable=False)
    finalized = Column(Boolean, default=False)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Связи
    votes = relationship("Vote", back_populates="session")
    creator = relationship("User", back_populates="created_sessions")


class Vote(Base):
    """Модель голоса"""
    __tablename__ = "votes"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("voting_sessions.id"), nullable=False)
    voter_id = Column(String(255), nullable=False)
    commitment = Column(String(64), nullable=False)
    nonce = Column(String(64))
    choice = Column(String(10))  # "yes" или "no"
    revealed = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=func.now())
    merkle_proof = Column(JSON)  # Доказательство Merkle
    
    # Связи
    session = relationship("VotingSession", back_populates="votes")


class User(Base):
    """Модель пользователя"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    public_key = Column(Text)  # Публичный ключ для шифрования
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    
    # Связи
    created_sessions = relationship("VotingSession", back_populates="creator")


# Pydantic модели для API
class VotingSessionBase(BaseModel):
    """Базовая модель сессии голосования"""
    title: str = Field(..., max_length=255)
    description: Optional[str] = None
    voters: List[Dict[str, Any]] = Field(..., min_items=1)
    start_time: datetime
    end_time: datetime
    reveal_time: datetime


class VotingSessionCreate(VotingSessionBase):
    """Модель для создания сессии голосования"""
    pass


class VotingSessionResponse(VotingSessionBase):
    """Модель ответа сессии голосования"""
    id: int
    merkle_root: str
    finalized: bool
    created_by: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class VoteBase(BaseModel):
    """Базовая модель голоса"""
    commitment: str = Field(..., min_length=64, max_length=64)
    merkle_proof: List[Dict[str, str]]


class VoteCreate(VoteBase):
    """Модель для создания голоса"""
    pass


class VoteResponse(VoteBase):
    """Модель ответа голоса"""
    id: int
    session_id: int
    voter_id: str
    nonce: Optional[str] = None
    choice: Optional[str] = None
    revealed: bool
    timestamp: datetime
    
    class Config:
        from_attributes = True


class VoteReveal(BaseModel):
    """Модель для раскрытия голоса"""
    choice: str = Field(..., regex="^(yes|no)$")
    nonce: str = Field(..., min_length=64, max_length=64)


class VotingResults(BaseModel):
    """Модель результатов голосования"""
    session_id: int
    total_votes: int
    yes_votes: int
    no_votes: int
    finalized: bool
    merkle_root: str


class VoterInfo(BaseModel):
    """Модель информации об избирателе"""
    id: str
    public_key: str
    name: Optional[str] = None
    email: Optional[str] = None


class MerkleProof(BaseModel):
    """Модель доказательства Merkle"""
    hash: str = Field(..., min_length=64, max_length=64)
    position: str = Field(..., regex="^(left|right)$")


class VoteCommitment(BaseModel):
    """Модель обязательства по голосу"""
    commitment: str = Field(..., min_length=64, max_length=64)
    nonce: str = Field(..., min_length=64, max_length=64)


class BlockchainVote(BaseModel):
    """Модель голоса для блокчейна"""
    session_id: int
    voter_address: str
    commitment: str
    merkle_proof: List[MerkleProof]
    timestamp: datetime


class BlockchainResults(BaseModel):
    """Модель результатов для блокчейна"""
    session_id: int
    merkle_root: str
    total_votes: int
    yes_votes: int
    no_votes: int
    finalized: bool
    block_number: Optional[int] = None
    transaction_hash: Optional[str] = None


# Модели для статистики
class VotingStats(BaseModel):
    """Статистика голосования"""
    total_sessions: int
    active_sessions: int
    completed_sessions: int
    total_votes_cast: int
    total_voters: int


class SessionStats(BaseModel):
    """Статистика конкретной сессии"""
    session_id: int
    registered_voters: int
    votes_cast: int
    votes_revealed: int
    participation_rate: float
    reveal_rate: float


# Модели для аудита
class AuditLog(BaseModel):
    """Лог аудита"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    action: str
    user_id: Optional[str] = None
    session_id: Optional[int] = None
    details: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    ip_address: Optional[str] = None


class SecurityEvent(BaseModel):
    """Событие безопасности"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    severity: str = Field(..., regex="^(low|medium|high|critical)$")
    description: str
    user_id: Optional[str] = None
    session_id: Optional[int] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    resolved: bool = False
