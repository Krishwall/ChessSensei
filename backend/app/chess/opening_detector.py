import json
from pathlib import Path

import chess
import chess.pgn

CATALOG_PATH = Path(__file__).with_name("openings_catalog.json")


def load_openings_catalog() -> list[dict]:
    with CATALOG_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


OPENINGS_CATALOG = load_openings_catalog()

# Sequence-keyed registry built from the external openings catalog.
OPENING_REGISTRY: dict[tuple[str, ...], dict] = {
    tuple(entry["moves"]): {
        "eco": entry.get("eco"),
        "name": entry["name"],
        "variation": entry.get("variation"),
    }
    for entry in OPENINGS_CATALOG
}


def get_header_value(headers, key):
    value = headers.get(key)

    if not value or value in ("?", "*"):
        return None

    return value.strip()


def detect_opening_from_headers(headers):
    """
    Extract opening information from PGN headers.
    """
    eco = get_header_value(headers, "ECO")
    name = get_header_value(headers, "Opening")
    variation = get_header_value(headers, "Variation")

    if name or eco:
        return {
            "eco": eco,
            "name": name,
            "variation": variation,
            "source": "pgn_headers",
        }

    return None


def detect_opening_from_moves(board):
    """
    Identify an opening and variation using the longest matching SAN prefix.
    """
    current_board = chess.Board()
    played_moves = []

    for move in board.move_stack:
        played_moves.append(current_board.san(move))
        current_board.push(move)

    best_match = None
    best_length = 0

    for sequence, opening in OPENING_REGISTRY.items():
        sequence_length = len(sequence)

        if sequence_length <= best_length:
            continue

        if tuple(played_moves[:sequence_length]) == sequence:
            best_match = opening
            best_length = sequence_length

    if best_match is None:
        return None

    return {
        **best_match,
        "moves_matched": best_length,
        "source": "move_sequence",
    }


def detect_opening(game: chess.pgn.Game):
    """
    Detect opening using PGN metadata first,
    then fall back to the move sequence catalog.
    """
    header_result = detect_opening_from_headers(game.headers)

    board = game.board()
    for move in game.mainline_moves():
        board.push(move)

    move_result = detect_opening_from_moves(board)

    if header_result is not None:
        if not header_result.get("variation") and move_result is not None:
            header_result["variation"] = move_result.get("variation")
        if not header_result.get("name") and move_result is not None:
            header_result["name"] = move_result.get("name")
        return header_result

    if move_result is not None:
        return move_result

    return {
        "eco": None,
        "name": "Unknown Opening",
        "variation": None,
        "source": "unrecognized",
    }
