import chess

from app.chess.game_context import (
    calculate_phase_score,
    detect_game_phase,
    get_game_context,
)


def test_initial_position_is_opening():
    board = chess.Board()

    assert calculate_phase_score(board) == 24
    assert detect_game_phase(board) == "opening"


def test_early_middle_game():
    board = chess.Board()

    moves = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6"]

    for move in moves:
        board.push_san(move)

    assert detect_game_phase(board) == "opening"


def test_middlegame():
    board = chess.Board()

    moves = [
        "e4",
        "e5",
        "Nf3",
        "Nc6",
        "Bb5",
        "a6",
        "Ba4",
        "Nf6",
        "O-O",
        "Be7",
        "Re1",
        "b5",
        "Bb3",
        "d6",
        "c3",
        "O-O",
        "h3",
        "Nb8",
        "d4",
        "Nbd7",
    ]

    for move in moves:
        board.push_san(move)

    assert board.fullmove_number == 11
    assert detect_game_phase(board) == "middlegame"


def test_endgame():
    board = chess.Board("8/8/8/8/8/4k3/8/4K3 w - - 0 50")

    assert calculate_phase_score(board) == 0
    assert detect_game_phase(board) == "endgame"


def test_game_context_structure():
    board = chess.Board()

    context = get_game_context(board)

    assert context["phase"] == "opening"
    assert context["phase_score"] == 24
    assert context["fullmove_number"] == 1
