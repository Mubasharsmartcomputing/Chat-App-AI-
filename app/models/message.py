import uuid
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, UniqueConstraint, Index, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base

class Message(Base):
    __tablename__ = 'messages'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey('conversations.id', ondelete='CASCADE'), nullable=False)
    sender_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    content_type = Column(String(20), nullable=False) # text, image, video, etc
    body = Column(Text)
    media_url = Column(Text)
    media_thumbnail_url = Column(Text)
    reply_to_message_id = Column(UUID(as_uuid=True), ForeignKey('messages.id'))
    is_view_once = Column(Boolean, default=False)
    expires_at = Column(DateTime(timezone=True))
    is_deleted = Column(Boolean, default=False)
    is_edited = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_messages_conversation_created', 'conversation_id', 'created_at'),
    )

    conversation = relationship("Conversation", back_populates="messages")
    sender = relationship("User")
    statuses = relationship("MessageStatus", back_populates="message", cascade="all, delete-orphan")
    reactions = relationship("MessageReaction", back_populates="message", cascade="all, delete-orphan")
    stars = relationship("StarredMessage", back_populates="message", cascade="all, delete-orphan")


class MessageStatus(Base):
    __tablename__ = 'message_status'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id = Column(UUID(as_uuid=True), ForeignKey('messages.id', ondelete='CASCADE'), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    status = Column(String(10), nullable=False) # 'sent', 'delivered', 'read'
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    __table_args__ = (UniqueConstraint('message_id', 'user_id'),)

    message = relationship("Message", back_populates="statuses")


class MessageReaction(Base):
    __tablename__ = 'message_reactions'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id = Column(UUID(as_uuid=True), ForeignKey('messages.id', ondelete='CASCADE'), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    emoji = Column(String(10), nullable=False)
    created_at = Column(DateTime(timezone=True), default=func.now())

    __table_args__ = (UniqueConstraint('message_id', 'user_id'),)

    message = relationship("Message", back_populates="reactions")


class StarredMessage(Base):
    __tablename__ = 'starred_messages'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id = Column(UUID(as_uuid=True), ForeignKey('messages.id', ondelete='CASCADE'), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    created_at = Column(DateTime(timezone=True), default=func.now())

    __table_args__ = (UniqueConstraint('message_id', 'user_id'),)

    message = relationship("Message", back_populates="stars")
