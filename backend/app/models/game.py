
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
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


class Game(Base):
    __tablename__ = "games"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "platform",
            "external_id",
            name="uq_game_user_platform_external_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    platform: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    external_id: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    white_player: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    black_player: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    result: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )

    pgn: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    eco: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )

    opening: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
    )

    analysis_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
    )

    total_moves: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    statistics: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    analyzed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    move_analyses: Mapped[list["MoveAnalysis"]] = relationship(
        back_populates="game",
        cascade="all, delete-orphan",
        order_by="MoveAnalysis.ply",
    )
