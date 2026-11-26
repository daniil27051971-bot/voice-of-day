from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin


class Suggestion(TimestampMixin, Base):
    __tablename__ = "suggestions"
    __table_args__ = (
        CheckConstraint(
            "char_length(title) BETWEEN 10 AND 200",
            name="title_length",
        ),
        CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'published')",
            name="status_valid",
        ),
        Index("ix_suggestions_status_created_at", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    question_id: Mapped[int | None] = mapped_column(
        ForeignKey("questions.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default="pending",
    )
    moderation_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    moderated_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    moderated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped["User"] = relationship(foreign_keys=[user_id])
    category: Mapped["Category"] = relationship(back_populates="suggestions")
    question: Mapped["Question"] = relationship(
        back_populates="suggestion",
        foreign_keys=[question_id],
    )
    moderator: Mapped["User"] = relationship(foreign_keys=[moderated_by])
    options: Mapped[list["SuggestionOption"]] = relationship(
        back_populates="suggestion",
        cascade="all, delete-orphan",
        order_by="SuggestionOption.position",
    )


class SuggestionOption(Base):
    __tablename__ = "suggestion_options"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 4", name="position_range"),
        CheckConstraint("char_length(btrim(text)) >= 1", name="text_not_blank"),
        UniqueConstraint(
            "suggestion_id",
            "position",
            name="uq_suggestion_options_suggestion_position",
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    suggestion_id: Mapped[int] = mapped_column(
        ForeignKey("suggestions.id", ondelete="CASCADE"),
        nullable=False,
    )
    text: Mapped[str] = mapped_column(String(100), nullable=False)
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    suggestion: Mapped["Suggestion"] = relationship(back_populates="options")
