import io

import chess
import chess.pgn

from app.chess.opening_detector import (
    OPENINGS_CATALOG,
    detect_opening,
    is_book_sequence,
)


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


def test_short_opening_under_five_plies_is_unrecognized():
    game = create_game("""
[Event "Test"]

1. e4 c5 *
""")

    result = detect_opening(game)

    assert result["name"] == "Unknown Opening"
    assert result["source"] == "unrecognized"


def test_detect_italian_game():
    game = create_game("""
[Event "Test"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 *
""")

    result = detect_opening(game)

    assert result["name"] == "Italian Game"
    assert result["variation"] is None


def test_detect_head_opening_without_variation():
    game = create_game("""
[Event "Test"]

1. d4 d5 2. e4 dxe4 3. Nc3 Nf6 4. f3 exf3 *
""")

    result = detect_opening(game)

    assert result["eco"] == "D00"
    assert result["name"] == "Blackmar-Diemer Gambit Accepted"
    assert result["variation"] is None


def test_detect_opening_variation_from_lichess_tsv():
    game = create_game("""
[Event "Test"]

1. d4 d5 2. e4 dxe4 3. Nc3 Nf6 4. f3 exf3 5. Nxf3 g6 *
""")

    result = detect_opening(game)

    assert result["eco"] == "D00"
    assert result["name"] == "Blackmar-Diemer Gambit Accepted"
    assert result["variation"] == "Bogoljubow Defense"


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


def test_is_book_sequence_tracks_catalog_prefixes():
    assert is_book_sequence(["e4"]) is True
    assert is_book_sequence(["e4", "e5", "Nf3", "Nc6", "Bb5"]) is True
    assert is_book_sequence(["d4", "d5", "e4", "dxe4", "Nc3", "Nf6", "f3", "exf3"]) is True
    assert is_book_sequence(["a3", "h5", "Nh3"]) is False


def test_all_catalog_openings_have_more_than_four_plies_and_legal_san():
    assert len(OPENINGS_CATALOG) >= 3000
    for entry in OPENINGS_CATALOG:
        assert len(entry["moves"]) > 4
    # Spot check a sample across all 5 files for legal SAN parsing
    for entry in OPENINGS_CATALOG[::50]:
        board = chess.Board()
        for san in entry["moves"]:
            move = board.parse_san(san)
            board.push(move)
