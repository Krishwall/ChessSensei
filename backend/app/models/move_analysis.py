
import uuid

from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MoveAnalysis(Base):
    __tablename__ = "move_analyses"

    __table_args__ = (
        UniqueConstraint(
            "game_id",
            "ply",
            name="uq_move_analysis_game_ply",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    game_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("games.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    ply: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    move_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    color: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    fen_before: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    fen_after: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    played_move: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    played_move_uci: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    best_move: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    best_move_uci: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    evaluation: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    mate: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    classification: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    centipawn_loss: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    mate_distance_loss: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    expected_points_loss: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    game_phase: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    phase_score: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    special: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    principal_variation: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True,
    )

    is_checkmate: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
    )

    engine_depth: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    coach_feedback: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    game: Mapped["Game"] = relationship(
        back_populates="move_analyses",
    )
