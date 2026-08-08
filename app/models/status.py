import uuid
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.session import Base

class StatusUpdate(Base):
    __tablename__ = 'status_updates'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    content_type = Column(String(10)) # 'text', 'image', 'video'
    content_url = Column(Text)
    caption = Column(Text)
    created_at = Column(DateTime(timezone=True), default=func.now())
    expires_at = Column(DateTime(timezone=True), server_default=text("now() + interval '24 hours'"))

    views = relationship("StatusView", back_populates="status", cascade="all, delete-orphan")


class StatusView(Base):
    __tablename__ = 'status_views'

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status_id = Column(UUID(as_uuid=True), ForeignKey('status_updates.id', ondelete='CASCADE'), nullable=False)
    viewer_id = Column(UUID(as_uuid=True), ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    viewed_at = Column(DateTime(timezone=True), default=func.now())

    __table_args__ = (UniqueConstraint('status_id', 'viewer_id'),)

    status = relationship("StatusUpdate", back_populates="views")
