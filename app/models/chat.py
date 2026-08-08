import uuid
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey, UniqueConstraint, Boolean, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base

class Conversation(Base):
    __tablename__ = 'conversations'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(String(10), nullable=False) # 'direct' or 'group'
    group_name = Column(String(100))
    group_avatar_url = Column(Text)
    group_description = Column(Text)
    disappearing_timer = Column(Integer) # in seconds
    created_by = Column(UUID(as_uuid=True), ForeignKey('users.id'))
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    participants = relationship("ConversationParticipant", back_populates="conversation", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

class ConversationParticipant(Base):
    __tablename__ = 'conversation_participants'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey('conversations.id', ondelete='CASCADE'), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    role = Column(String(10), default='member') # 'admin' or 'member'
    joined_at = Column(DateTime(timezone=True), default=func.now())
    is_muted = Column(Boolean, default=False)
    last_read_message_id = Column(UUID(as_uuid=True))

    __table_args__ = (UniqueConstraint('conversation_id', 'user_id'),)

    conversation = relationship("Conversation", back_populates="participants")
    user = relationship("User")
