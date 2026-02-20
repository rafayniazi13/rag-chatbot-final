from datetime import datetime, timedelta
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Text, Boolean, Float, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import secrets
import hashlib

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    api_key_hash = Column(String(64), unique=True, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    queries_today = Column(Integer, default=0, nullable=False)
    last_query_date = Column(DateTime, default=datetime.utcnow)
    rate_limit_per_min = Column(Integer, default=10, nullable=False)
    rate_limit_per_hour = Column(Integer, default=100, nullable=False)

    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")

    def reset_daily_quota(self):
        today = datetime.utcnow().date()
        last_query = self.last_query_date.date() if self.last_query_date else today
        if last_query < today:
            self.queries_today = 0
            self.last_query_date = datetime.utcnow()

    @staticmethod
    def hash_api_key(api_key: str) -> str:
        return hashlib.sha256(api_key.encode()).hexdigest()

    @staticmethod
    def generate_api_key() -> str:
        return f"rag_{secrets.token_urlsafe(32)}"


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    chunk_count = Column(Integer, default=0)
    version = Column(String(50), default="unversioned")
    module = Column(String(100), default="general")
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="documents")

    __table_args__ = (
        Index('ix_documents_user_version', 'user_id', 'version'),
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    session_id = Column(String(36), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="conversations")

    __table_args__ = (
        Index('ix_conversations_session_created', 'session_id', 'created_at'),
    )


class QueryLog(Base):
    __tablename__ = "query_logs"

    id = Column(String(36), primary_key=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    query = Column(Text, nullable=False)
    response_time_ms = Column(Float, nullable=False)
    num_chunks = Column(Integer, default=0)
    confidence = Column(String(20))
    refused = Column(Boolean, default=False)
    error = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
