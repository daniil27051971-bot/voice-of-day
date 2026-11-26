from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin


class Vote(CreatedAtMixin, Base):
    __tablename__ = "votes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["option_id", "question_id"],
            ["options.id", "options.question_id"],
            ondelete="RESTRICT",
            name="fk_votes_option_question",
        ),
        UniqueConstraint("user_id", "question_id", name="uq_votes_user_question"),
        Index("ix_votes_question_option", "question_id", "option_id"),
        Index("ix_votes_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    option_id: Mapped[int] = mapped_column(nullable=False)

    user: Mapped["User"] = relationship()
    question: Mapped["Question"] = relationship(back_populates="votes")


class Feedback(CreatedAtMixin, Base):
    __tablename__ = "feedback"
    __table_args__ = (
        ForeignKeyConstraint(
            ["user_id", "question_id"],
            ["votes.user_id", "votes.question_id"],
            ondelete="RESTRICT",
            name="fk_feedback_vote",
        ),
        UniqueConstraint(
            "user_id",
            "question_id",
            name="uq_feedback_user_question",
        ),
        CheckConstraint("rating BETWEEN 1 AND 5", name="rating_range"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(nullable=False)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    is_clear: Mapped[bool] = mapped_column(nullable=False)
    comment: Mapped[str | None] = mapped_column(String(500), nullable=True)

    question: Mapped["Question"] = relationship(back_populates="feedback")
