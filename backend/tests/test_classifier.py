import chess
import chess.engine

from app.chess.classifier import calculate_expected_points, classify_move


def test_best_move():
    score = chess.engine.PovScore(chess.engine.Cp(50), chess.WHITE)

    result = classify_move(score, score, "white", "e2e4", "e2e4")

    assert result["classification"] == "best"


def test_white_blunder():
    best = chess.engine.PovScore(chess.engine.Cp(100), chess.WHITE)

    played = chess.engine.PovScore(chess.engine.Cp(-200), chess.WHITE)

    result = classify_move(best, played, "white", "e2e3", "e2e4")

    assert result["classification"] == "blunder"
    assert result["centipawn_loss"] == 300


def test_black_blunder():
    best = chess.engine.PovScore(chess.engine.Cp(-100), chess.WHITE)

    played = chess.engine.PovScore(chess.engine.Cp(200), chess.WHITE)

    result = classify_move(best, played, "black", "e7e6", "e7e5")

    assert result["classification"] == "blunder"
    assert result["centipawn_loss"] == 300


def test_missed_forced_mate():
    best = chess.engine.PovScore(chess.engine.Mate(1), chess.WHITE)

    played = chess.engine.PovScore(chess.engine.Cp(200), chess.WHITE)

    result = classify_move(best, played, "white", "e2e3", "e2e4")

    assert result["classification"] == "missed_win"
    assert result["special"] == "lost_forced_mate"


def test_allowed_opponent_mate():
    best = chess.engine.PovScore(chess.engine.Cp(100), chess.WHITE)

    played = chess.engine.PovScore(chess.engine.Mate(-2), chess.WHITE)

    result = classify_move(best, played, "white", "e2e3", "e2e4")

    assert result["classification"] == "blunder"
    assert result["special"] == "allowed_forced_mate"


def test_missed_faster_mate():
    best = chess.engine.PovScore(chess.engine.Mate(1), chess.WHITE)

    played = chess.engine.PovScore(chess.engine.Mate(3), chess.WHITE)

    result = classify_move(best, played, "white", "e2e3", "e2e4")

    assert result["classification"] == "good"
    assert result["special"] == "missed_faster_mate"
    assert result["mate_distance_loss"] == 2


def test_black_allowed_forced_mate():
    best = chess.engine.PovScore(chess.engine.Cp(-100), chess.WHITE)

    played = chess.engine.PovScore(chess.engine.Mate(2), chess.WHITE)

    result = classify_move(best, played, "black", "e7e6", "e7e5")

    assert result["classification"] == "blunder"
    assert result["special"] == "allowed_forced_mate"


def test_equal_position_expected_points():
    score = chess.engine.PovScore(chess.engine.Cp(0), chess.WHITE)

    result = calculate_expected_points(score, "white", 20)

    assert 0.4 <= result <= 0.6


def test_winning_position_expected_points():
    score = chess.engine.PovScore(chess.engine.Cp(300), chess.WHITE)

    white_ep = calculate_expected_points(score, "white", 20)

    black_ep = calculate_expected_points(score, "black", 20)

    assert white_ep > black_ep


def test_mate_expected_points():
    score = chess.engine.PovScore(chess.engine.Mate(3), chess.WHITE)

    result = calculate_expected_points(score, "white", 30)

    assert result == 1.0


def test_losing_mate_expected_points():
    score = chess.engine.PovScore(chess.engine.Mate(3), chess.WHITE)

    result = calculate_expected_points(score, "black", 30)

    assert result == 0.0


def test_checkmate_position_expected_points():
    board = chess.Board("7k/6Q1/5K2/8/8/8/8/8 b - - 0 1")

    score = chess.engine.PovScore(chess.engine.Mate(0), chess.BLACK)

    result = calculate_expected_points(score, "white", board.ply(), board)

    assert board.is_checkmate()
    assert result == 1.0


def test_missed_immediate_mate_but_still_winning():
    best = chess.engine.PovScore(chess.engine.Mate(0), chess.WHITE)

    played = chess.engine.PovScore(chess.engine.Mate(2), chess.WHITE)

    result = classify_move(
        best, played, "white", "e6e1", "e6a2", best_move_checkmates=True
    )

    assert result["classification"] == "good"
    assert result["special"] == "missed_faster_mate"
    assert result["mate_distance_loss"] == 2


def test_great_move_when_only_best_move_exists():
    best = chess.engine.PovScore(chess.engine.Cp(220), chess.WHITE)
    second_best = chess.engine.PovScore(chess.engine.Cp(20), chess.WHITE)

    result = classify_move(
        best,
        best,
        "white",
        "e2e4",
        "e2e4",
        second_best_score=second_best,
        legal_moves_count=20,
    )

    assert result["classification"] == "great"
    assert result["special"] == "only_best_move"


def test_best_move_not_great_when_alternatives_are_close():
    best = chess.engine.PovScore(chess.engine.Cp(120), chess.WHITE)
    second_best = chess.engine.PovScore(chess.engine.Cp(90), chess.WHITE)

    result = classify_move(
        best,
        best,
        "white",
        "e2e4",
        "e2e4",
        second_best_score=second_best,
        legal_moves_count=20,
    )

    assert result["classification"] == "best"


def test_brilliant_move_on_winning_rook_sacrifice():
    # White rook on e1 sacrifices itself on e7 (defended by Black king on f8 / pawn on d6)
    board = chess.Board("5k2/4p3/3p4/8/8/8/8/4R2K w - - 0 1")
    move = chess.Move.from_uci("e1e7")
    best = chess.engine.PovScore(chess.engine.Cp(350), chess.WHITE)

    result = classify_move(
        best,
        best,
        "white",
        "e1e7",
        "e1e7",
        board_before=board,
        played_move=move,
    )

    assert result["classification"] == "brilliant"
    assert result["special"] == "major_piece_sacrifice"


def test_brilliant_move_on_winning_queen_sacrifice():
    # White queen sacrifices onto h7 defended by Black's king on g8 with a winning mate
    board = chess.Board("6k1/7p/8/8/8/8/2Q5/6K1 w - - 0 1")
    move = chess.Move.from_uci("c2h7")
    best = chess.engine.PovScore(chess.engine.Mate(3), chess.WHITE)

    result = classify_move(
        best,
        best,
        "white",
        "c2h7",
        "c2h7",
        board_before=board,
        played_move=move,
    )

    assert result["classification"] == "brilliant"
    assert result["special"] == "major_piece_sacrifice"


def test_great_move_when_only_move_avoids_mate():
    best = chess.engine.PovScore(chess.engine.Cp(10), chess.WHITE)
    second_best = chess.engine.PovScore(chess.engine.Mate(-2), chess.WHITE)

    result = classify_move(
        best,
        best,
        "white",
        "g1h1",
        "g1h1",
        second_best_score=second_best,
        legal_moves_count=12,
    )

    assert result["classification"] == "great"
    assert result["special"] == "only_best_move"


def test_major_piece_sacrifice_not_brilliant_when_losing():
    board = chess.Board("6k1/7p/8/8/8/8/2Q5/6K1 w - - 0 1")
    move = chess.Move.from_uci("c2h7")
    best = chess.engine.PovScore(chess.engine.Cp(-400), chess.WHITE)

    result = classify_move(
        best,
        best,
        "white",
        "c2h7",
        "c2h7",
        board_before=board,
        played_move=move,
    )

    assert result["classification"] != "brilliant"


def test_wrong_move_still_winning_without_piece_loss_is_mistake():
    best = chess.engine.PovScore(chess.engine.Cp(650), chess.WHITE)
    played = chess.engine.PovScore(chess.engine.Cp(430), chess.WHITE)

    result = classify_move(
        best,
        played,
        "white",
        "e2e3",
        "e2e4",
    )

    assert result["classification"] == "mistake"
    assert result["centipawn_loss"] == 220


def test_hanging_piece_without_equal_exchange_is_blunder():
    # White moves Knight from f3 to g5 where Black pawn on h6 captures it for free
    board = chess.Board("rnbqkbnr/pppp1pp1/7p/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 3")
    move = chess.Move.from_uci("f3g5")
    best = chess.engine.PovScore(chess.engine.Cp(40), chess.WHITE)
    played = chess.engine.PovScore(chess.engine.Cp(-260), chess.WHITE)

    result = classify_move(
        best,
        played,
        "white",
        "f3g5",
        "f1c4",
        board_before=board,
        played_move=move,
    )

    assert result["classification"] == "blunder"
