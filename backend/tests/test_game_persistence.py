
import uuid

import pytest
from sqlalchemy import select, func

from app.models import User, Game, MoveAnalysis

from app.services.game_persistence import (
    GamePersistenceService,
    DuplicateGameError,
)


def create_test_user(db):
    user = User(
        email=f"test-{uuid.uuid4()}@example.com"
    )

    db.add(user)
    db.commit()

    return user


def create_sample_analysis():
    return {
        "headers": {
            "White": "Krish",
            "Black": "Opponent",
            "Result": "1-0",
        },
        "opening": {
            "eco": "C60",
            "name": "Ruy Lopez",
            "variation": None,
        },
        "statistics": {
            "white": {"blunders": 0},
            "black": {"blunders": 1},
        },
        "move_analyses": [
            {
                "move_number": 1,
                "color": "white",
                "fen_before": "initial_fen",
                "fen_after": "after_e4_fen",
                "played_move": "e4",
                "played_move_uci": "e2e4",
                "best_move": "e4",
                "classification": "best",
                "centipawn_loss": 0,
                "expected_points_loss": 0,
                "evaluation_before": {
                    "evaluation": 0.25,
                    "mate": None,
                    "best_move_uci": "e2e4",
                    "principal_variation": ["e2e4", "e7e5"],
                    "depth": 15,
                },
            },
            {
                "move_number": 1,
                "color": "black",
                "fen_before": "after_e4_fen",
                "fen_after": "after_e5_fen",
                "played_move": "e5",
                "played_move_uci": "e7e5",
                "best_move": "e5",
                "classification": "good",
                "centipawn_loss": 10,
                "expected_points_loss": 0.01,
                "evaluation_before": {
                    "evaluation": 0.20,
                    "mate": None,
                    "best_move_uci": "e7e5",
                    "principal_variation": ["e7e5", "g1f3"],
                    "depth": 15,
                },
            },
        ],
    }


def test_save_complete_game(db_session):
    user = create_test_user(db_session)

    result = GamePersistenceService.save_analyzed_game(
        db=db_session,
        user_id=user.id,
        platform="chess.com",
        external_id="test-game-001",
        pgn='1. e4 e5 *',
        analysis_result=create_sample_analysis(),
    )

    assert result["saved_moves"] == 2
    assert result["status"] == "completed"

    game = db_session.scalar(
        select(Game).where(Game.id == uuid.UUID(result["game_id"]))
    )

    assert game is not None
    assert game.opening == "Ruy Lopez"
    assert game.analysis_status == "completed"

    assert len(game.move_analyses) == 2
    assert [move.ply for move in game.move_analyses] == [1, 2]


def test_duplicate_game_is_rejected(db_session):
    user = create_test_user(db_session)

    arguments = {
        "db": db_session,
        "user_id": user.id,
        "platform": "chess.com",
        "external_id": "duplicate-game-001",
        "pgn": "1. e4 e5 *",
        "analysis_result": create_sample_analysis(),
    }

    GamePersistenceService.save_analyzed_game(**arguments)

    with pytest.raises(DuplicateGameError):
        GamePersistenceService.save_analyzed_game(**arguments)

    count = db_session.scalar(
        select(func.count())
        .select_from(Game)
        .where(Game.external_id == "duplicate-game-001")
    )

    assert count == 1


def test_failed_save_rolls_back_game(db_session):
    user = create_test_user(db_session)

    invalid_analysis = create_sample_analysis()

    # Missing required fen_before field.
    del invalid_analysis["move_analyses"][0]["fen_before"]

    with pytest.raises(KeyError):
        GamePersistenceService.save_analyzed_game(
            db=db_session,
            user_id=user.id,
            platform="chess.com",
            external_id="failed-game-001",
            pgn="1. e4 e5 *",
            analysis_result=invalid_analysis,
        )

    count = db_session.scalar(
        select(func.count())
        .select_from(Game)
        .where(Game.external_id == "failed-game-001")
    )

    assert count == 0

    move_count = db_session.scalar(
        select(func.count()).select_from(MoveAnalysis)
    )

    assert move_count == 0
