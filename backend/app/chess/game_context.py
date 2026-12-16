import chess

PIECE_PHASE_VALUES = {
    chess.QUEEN: 4,
    chess.ROOK: 2,
    chess.BISHOP: 1,
    chess.KNIGHT: 1,
    chess.PAWN: 0,
}


def calculate_phase_score(board: chess.Board) -> int:
    """
    Calculate remaining material phase score.

    Initial position = 24.
    Lower score means fewer major and minor pieces remain.
    """
    phase_score = 0

    for piece_type, weight in PIECE_PHASE_VALUES.items():
        white_count = len(board.pieces(piece_type, chess.WHITE))
        black_count = len(board.pieces(piece_type, chess.BLACK))

        phase_score += (white_count + black_count) * weight

    return phase_score


def detect_game_phase(board: chess.Board) -> str:
    """
    Classify a chess position into opening, middlegame, or endgame.
    """
    phase_score = calculate_phase_score(board)

    if phase_score <= 6:
        return "endgame"

    if board.fullmove_number <= 10 and phase_score >= 18:
        return "opening"

    return "middlegame"


def get_game_context(board: chess.Board) -> dict:
    """
    Return game-phase metadata for a position.
    """
    return {
        "phase": detect_game_phase(board),
        "phase_score": calculate_phase_score(board),
        "fullmove_number": board.fullmove_number,
    }
