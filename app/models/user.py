import uuid
from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base

class User(Base):
    __tablename__ = 'users'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    phone_number = Column(String(20), unique=True, nullable=False)
    display_name = Column(String(100), nullable=False)
    about = Column(Text, default='Hey there! I am using WhatsApp Clone.')
    avatar_url = Column(Text)
    last_seen = Column(DateTime(timezone=True))
    is_online = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=func.now())
    updated_at = Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())

    # Relationships
    contacts = relationship("Contact", foreign_keys="Contact.owner_id", back_populates="owner")
    devices = relationship("Device", back_populates="user", cascade="all, delete-orphan")

class Contact(Base):
    __tablename__ = 'contacts'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    contact_user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    nickname = Column(String(100))
    created_at = Column(DateTime(timezone=True), default=func.now())

    __table_args__ = (UniqueConstraint('owner_id', 'contact_user_id'),)

    owner = relationship("User", foreign_keys=[owner_id], back_populates="contacts")
    contact_user = relationship("User", foreign_keys=[contact_user_id])

class Device(Base):
    __tablename__ = 'devices'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    push_token = Column(Text, nullable=False)
    platform = Column(String(10)) # ios, android, web
    created_at = Column(DateTime(timezone=True), default=func.now())

    user = relationship("User", back_populates="devices")

class BlockedUser(Base):
    __tablename__ = 'blocked_users'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    blocker_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    blocked_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    created_at = Column(DateTime(timezone=True), default=func.now())

    __table_args__ = (UniqueConstraint('blocker_id', 'blocked_id'),)
