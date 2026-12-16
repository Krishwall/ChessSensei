import io

import chess
import chess.pgn

from app.chess.opening_detector import OPENINGS_CATALOG, detect_opening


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


def test_detect_variation_from_catalog():
    game = create_game("""
[Event "Test"]

1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 5. Nc3 a6 *
""")

    result = detect_opening(game)

    assert result["eco"] == "B90"
    assert result["name"] == "Sicilian Defense"
    assert result["variation"] == "Najdorf Variation"
    assert result["source"] == "move_sequence"


def test_all_catalog_openings_have_valid_legal_san_moves():
    assert len(OPENINGS_CATALOG) >= 100
    for entry in OPENINGS_CATALOG:
        board = chess.Board()
        for san in entry["moves"]:
            move = board.parse_san(san)
            board.push(move)
