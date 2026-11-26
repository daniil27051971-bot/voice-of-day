from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin


class Question(TimestampMixin, Base):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint(
            "char_length(title) BETWEEN 10 AND 200",
            name="title_length",
        ),
        CheckConstraint(
            "status IN ('draft', 'published', 'archived')",
            name="status_valid",
        ),
        CheckConstraint(
            "status <> 'published' OR publish_date IS NOT NULL",
            name="published_requires_date",
        ),
        Index(
            "uq_questions_published_date",
            "publish_date",
            unique=True,
            postgresql_where=text("status = 'published'"),
        ),
        Index("ix_questions_status_publish_date", "status", "publish_date"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        server_default="draft",
    )
    publish_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    archived_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    category: Mapped["Category"] = relationship(back_populates="questions")
    options: Mapped[list["Option"]] = relationship(
        back_populates="question",
        cascade="all, delete-orphan",
        order_by="Option.position",
    )
    votes: Mapped[list["Vote"]] = relationship(back_populates="question")
    feedback: Mapped[list["Feedback"]] = relationship(back_populates="question")
    suggestion: Mapped["Suggestion"] = relationship(
        back_populates="question",
        uselist=False,
    )


class Option(Base):
    __tablename__ = "options"
    __table_args__ = (
        CheckConstraint("position BETWEEN 1 AND 4", name="position_range"),
        CheckConstraint("char_length(btrim(text)) >= 1", name="text_not_blank"),
        UniqueConstraint(
            "question_id",
            "position",
            name="uq_options_question_position",
        ),
        UniqueConstraint("id", "question_id", name="uq_options_id_question"),
        Index(
            "uq_options_question_text_lower",
            "question_id",
            text("lower(text)"),
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
    )
    text: Mapped[str] = mapped_column(String(100), nullable=False)
    position: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    question: Mapped["Question"] = relationship(back_populates="options")
