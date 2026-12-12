
import chess
import chess.pgn
import io

from app.chess.opening_detector import detect_opening


def create_game(moves):
    pgn = io.StringIO(moves)
    return chess.pgn.read_game(pgn)


def test_detect_opening_from_headers():
    game = create_game("""
[Event "Test"]
[ECO "C60"]
[Opening "Ruy Lopez"]
[Variation "Morphy Defense"]

1. e4 e5 2. Nf3 Nc6 3. Bb5 *
""")

    result = detect_opening(game)

    assert result["name"] == "Ruy Lopez"
    assert result["eco"] == "C60"
    assert result["source"] == "pgn_headers"


def test_detect_sicilian_from_moves():
    game = create_game("""
[Event "Test"]

1. e4 c5 *
""")

    result = detect_opening(game)

    assert result["name"] == "Sicilian Defense"
    assert result["source"] == "move_sequence"


def test_detect_italian_game():
    game = create_game("""
[Event "Test"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 *
""")

    result = detect_opening(game)

    assert result["name"] == "Italian Game"


def test_unknown_opening():
    game = create_game("""
[Event "Test"]

1. a3 a6 *
""")

    result = detect_opening(game)

    assert result["name"] == "Unknown Opening"
    assert result["source"] == "unrecognized"


def test_headers_take_priority():
    game = create_game("""
[Event "Test"]
[ECO "B20"]
[Opening "Sicilian Defense"]

1. e4 c5 *
""")

    result = detect_opening(game)

    assert result["source"] == "pgn_headers"
    assert result["eco"] == "B20"
