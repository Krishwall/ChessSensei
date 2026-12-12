
import chess
import chess.pgn


# Initial opening registry.
# Move sequences are expressed in SAN.
OPENING_REGISTRY = {
    ("e4", "c5"): {
        "eco": None,
        "name": "Sicilian Defense",
        "variation": None,
    },
    ("e4", "e6"): {
        "eco": None,
        "name": "French Defense",
        "variation": None,
    },
    ("e4", "e5", "Nf3", "Nc6", "Bb5"): {
        "eco": None,
        "name": "Ruy Lopez",
        "variation": None,
    },
    ("d4", "d5", "c4"): {
        "eco": None,
        "name": "Queen's Gambit",
        "variation": None,
    },
    ("e4", "e5", "Nf3", "Nc6", "Bc4"): {
        "eco": None,
        "name": "Italian Game",
        "variation": None,
    },
    ("e4", "c6"): {
        "eco": None,
        "name": "Caro-Kann Defense",
        "variation": None,
    },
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
    Identify an opening using the longest matching SAN prefix.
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
        "source": "move_sequence",
    }


def detect_opening(game: chess.pgn.Game):
    """
    Detect opening using PGN metadata first,
    then fall back to the move sequence.
    """
    header_result = detect_opening_from_headers(game.headers)

    if header_result is not None:
        return header_result

    board = game.board()

    for move in game.mainline_moves():
        board.push(move)

    move_result = detect_opening_from_moves(board)

    if move_result is not None:
        return move_result

    return {
        "eco": None,
        "name": "Unknown Opening",
        "variation": None,
        "source": "unrecognized",
    }
