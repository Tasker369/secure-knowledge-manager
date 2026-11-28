from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.orm import Mapped, relationship

from .db import Base

note_tags = Table(
    "note_tags",
    Base.metadata,
    Column("note_id", ForeignKey("notes.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = Column(Integer, primary_key=True)
    username: Mapped[str] = Column(String(64), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = Column(String(255), nullable=False)
    created_at: Mapped[datetime] = Column(DateTime(timezone=True), default=_utcnow)


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = Column(Integer, primary_key=True)
    name: Mapped[str] = Column(String(64), unique=True, nullable=False, index=True)

    notes: Mapped[list[Note]] = relationship(  # type: ignore[name-defined]
        "Note", secondary=note_tags, back_populates="tags"
    )


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = Column(Integer, primary_key=True)
    title: Mapped[str] = Column(String(200), nullable=False)
    content: Mapped[str] = Column(Text, nullable=False, default="")
    file_path: Mapped[str | None] = Column(String(500), nullable=True)
    created_at: Mapped[datetime] = Column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = Column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    tags: Mapped[list[Tag]] = relationship(
        "Tag", secondary=note_tags, back_populates="notes"
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = Column(Integer, primary_key=True)
    user_id: Mapped[int] = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash: Mapped[str] = Column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = Column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = Column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = Column(DateTime(timezone=True), default=_utcnow)


class NoteEmbedding(Base):
    __tablename__ = "note_embeddings"

    note_id: Mapped[int] = Column(
        Integer, ForeignKey("notes.id", ondelete="CASCADE"), primary_key=True
    )
    vector_json: Mapped[str] = Column(Text, nullable=False)
    model: Mapped[str] = Column(String(100), nullable=False)
    updated_at: Mapped[datetime] = Column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class AuditLog(Base):
    """Security-relevant events. Never stores note content."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = Column(Integer, primary_key=True)
    event: Mapped[str] = Column(String(64), nullable=False, index=True)
    username: Mapped[str | None] = Column(String(64), nullable=True)
    ip_address: Mapped[str | None] = Column(String(64), nullable=True)
    target_id: Mapped[int | None] = Column(Integer, nullable=True)
    detail_json: Mapped[str | None] = Column(Text, nullable=True)
    created_at: Mapped[datetime] = Column(
        DateTime(timezone=True), default=_utcnow, index=True
    )
