import csv
import re
from pathlib import Path

import chess
import chess.pgn

LICHESS_DIR = Path(__file__).with_name("lichess_openings")
TSV_FILES = ("a.tsv", "b.tsv", "c.tsv", "d.tsv", "e.tsv")
MIN_OPENING_PLIES = 5  # Strictly more than 4 plies (half-moves) in PGN
MOVE_NUMBER_RE = re.compile(r"^\d+\.+$")


def parse_pgn_moves(pgn_text: str) -> list[str]:
    tokens = pgn_text.strip().split()
    return [tok for tok in tokens if not MOVE_NUMBER_RE.match(tok)]


def split_opening_name(full_name: str) -> tuple[str, str | None]:
    if ": " in full_name:
        head, variation = full_name.split(": ", 1)
        return head.strip(), variation.strip()
    return full_name.strip(), None


def load_openings_catalog() -> list[dict]:
    entries: list[dict] = []
    for filename in TSV_FILES:
        path = LICHESS_DIR / filename
        if not path.exists():
            continue
        with path.open("r", encoding="utf-8") as fh:
            reader = csv.DictReader(fh, delimiter="\t")
            for row in reader:
                eco = (row.get("eco") or "").strip() or None
                raw_name = (row.get("name") or "").strip()
                pgn_text = (row.get("pgn") or "").strip()
                if not raw_name or not pgn_text:
                    continue
                moves = parse_pgn_moves(pgn_text)
                if len(moves) < MIN_OPENING_PLIES:
                    continue
                head_name, variation = split_opening_name(raw_name)
                entries.append(
                    {
                        "eco": eco,
                        "name": head_name,
                        "variation": variation,
                        "full_name": raw_name,
                        "moves": moves,
                    }
                )
    return entries


OPENINGS_CATALOG = load_openings_catalog()

# Sequence-keyed registry built from the Lichess openings TSV files (>4 plies).
OPENING_REGISTRY: dict[tuple[str, ...], dict] = {
    tuple(entry["moves"]): {
        "eco": entry.get("eco"),
        "name": entry["name"],
        "variation": entry.get("variation"),
    }
    for entry in OPENINGS_CATALOG
}

# Every SAN prefix of any catalog opening/variation is considered a book move sequence.
BOOK_PREFIXES: set[tuple[str, ...]] = {
    tuple(entry["moves"][:length])
    for entry in OPENINGS_CATALOG
    for length in range(1, len(entry["moves"]) + 1)
}


def is_book_sequence(played_moves: list[str] | tuple[str, ...]) -> bool:
    """Return True while the played SAN move sequence follows a known book line."""
    return tuple(played_moves) in BOOK_PREFIXES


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
        if name and ": " in name and not variation:
            name, variation = split_opening_name(name)
        return {
            "eco": eco,
            "name": name,
            "variation": variation,
            "source": "pgn_headers",
        }

    return None


def detect_opening_from_moves(board):
    """
    Identify an opening and variation using the longest matching SAN prefix
    from the Lichess openings catalog (>4 plies).
    """
    current_board = chess.Board()
    played_moves = []

    for move in board.move_stack:
        played_moves.append(current_board.san(move))
        current_board.push(move)

    if len(played_moves) < MIN_OPENING_PLIES:
        return None

    best_match = None
    best_length = 0

    for length in range(len(played_moves), MIN_OPENING_PLIES - 1, -1):
        prefix = tuple(played_moves[:length])
        opening = OPENING_REGISTRY.get(prefix)
        if opening is not None:
            best_match = opening
            best_length = length
            break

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
    then fall back to the Lichess move sequence catalog.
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
