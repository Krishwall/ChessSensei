import chess
import chess.engine

from app.chess.classifier import (
    classify_move,
    calculate_expected_points
)

def test_best_move():
    score = chess.engine.PovScore(
        chess.engine.Cp(50),
        chess.WHITE
    )

    result = classify_move(
        score,
        score,
        "white",
        "e2e4",
        "e2e4"
    )

    assert result["classification"] == "best"


def test_white_blunder():
    best = chess.engine.PovScore(
        chess.engine.Cp(100),
        chess.WHITE
    )

    played = chess.engine.PovScore(
        chess.engine.Cp(-200),
        chess.WHITE
    )

    result = classify_move(
        best,
        played,
        "white",
        "e2e3",
        "e2e4"
    )

    assert result["classification"] == "blunder"
    assert result["centipawn_loss"] == 300


def test_black_blunder():
    best = chess.engine.PovScore(
        chess.engine.Cp(-100),
        chess.WHITE
    )

    played = chess.engine.PovScore(
        chess.engine.Cp(200),
        chess.WHITE
    )

    result = classify_move(
        best,
        played,
        "black",
        "e7e6",
        "e7e5"
    )

    assert result["classification"] == "blunder"
    assert result["centipawn_loss"] == 300

def test_missed_forced_mate():
    best = chess.engine.PovScore(
        chess.engine.Mate(1),
        chess.WHITE
    )

    played = chess.engine.PovScore(
        chess.engine.Cp(200),
        chess.WHITE
    )

    result = classify_move(
        best, played, "white", "e2e3", "e2e4"
    )

    assert result["classification"] == "missed_win"
    assert result["special"] == "lost_forced_mate"


def test_allowed_opponent_mate():
    best = chess.engine.PovScore(
        chess.engine.Cp(100),
        chess.WHITE
    )

    played = chess.engine.PovScore(
        chess.engine.Mate(-2),
        chess.WHITE
    )

    result = classify_move(
        best, played, "white", "e2e3", "e2e4"
    )

    assert result["classification"] == "blunder"
    assert result["special"] == "allowed_forced_mate"


def test_missed_faster_mate():
    best = chess.engine.PovScore(
        chess.engine.Mate(1),
        chess.WHITE
    )

    played = chess.engine.PovScore(
        chess.engine.Mate(3),
        chess.WHITE
    )

    result = classify_move(
        best, played, "white", "e2e3", "e2e4"
    )

    assert result["classification"] == "good"
    assert result["special"] == "missed_faster_mate"
    assert result["mate_distance_loss"] == 2


def test_black_allowed_forced_mate():
    best = chess.engine.PovScore(
        chess.engine.Cp(-100),
        chess.WHITE
    )

    played = chess.engine.PovScore(
        chess.engine.Mate(2),
        chess.WHITE
    )

    result = classify_move(
        best, played, "black", "e7e6", "e7e5"
    )

    assert result["classification"] == "blunder"
    assert result["special"] == "allowed_forced_mate"

def test_equal_position_expected_points():
    score = chess.engine.PovScore(
        chess.engine.Cp(0),
        chess.WHITE
    )

    result = calculate_expected_points(
        score,
        "white",
        20
    )

    assert 0.4 <= result <= 0.6


def test_winning_position_expected_points():
    score = chess.engine.PovScore(
        chess.engine.Cp(300),
        chess.WHITE
    )

    white_ep = calculate_expected_points(
        score,
        "white",
        20
    )

    black_ep = calculate_expected_points(
        score,
        "black",
        20
    )

    assert white_ep > black_ep


def test_mate_expected_points():
    score = chess.engine.PovScore(
        chess.engine.Mate(3),
        chess.WHITE
    )

    result = calculate_expected_points(
        score,
        "white",
        30
    )

    assert result == 1.0


def test_losing_mate_expected_points():
    score = chess.engine.PovScore(
        chess.engine.Mate(3),
        chess.WHITE
    )

    result = calculate_expected_points(
        score,
        "black",
        30
    )

    assert result == 0.0

def test_checkmate_position_expected_points():
    board = chess.Board(
        "7k/6Q1/5K2/8/8/8/8/8 b - - 0 1"
    )

    score = chess.engine.PovScore(
        chess.engine.Mate(0),
        chess.BLACK
    )

    result = calculate_expected_points(
        score,
        "white",
        board.ply(),
        board
    )

    assert board.is_checkmate()
    assert result == 1.0


def test_missed_immediate_mate_but_still_winning():
    best = chess.engine.PovScore(
        chess.engine.Mate(0),
        chess.WHITE
    )

    played = chess.engine.PovScore(
        chess.engine.Mate(2),
        chess.WHITE
    )

    result = classify_move(
        best,
        played,
        "white",
        "e6e1",
        "e6a2",
        best_move_checkmates=True
    )

    assert result["classification"] == "good"
    assert result["special"] == "missed_faster_mate"
    assert result["mate_distance_loss"] == 2