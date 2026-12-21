import chess

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}

MAJOR_PIECES = {chess.ROOK, chess.QUEEN}


def _cheapest_attacker_value(
    board: chess.Board, attacker_color: bool, square: int
) -> int | None:
    attackers = board.attackers(attacker_color, square)
    if not attackers:
        return None
    values = [
        PIECE_VALUES.get(board.piece_type_at(sq), 0)
        for sq in attackers
        if board.piece_type_at(sq) is not None
    ]
    non_king = [v for v in values if v > 0]
    if non_king:
        return min(non_king)
    return 0 if values else None


def is_winning_major_piece_sacrifice(
    board_before: chess.Board | None,
    played_move: chess.Move | None,
    best_score,
    played_score,
    color: str,
) -> bool:
    """
    Detect a winning major-piece (Queen or Rook) sacrifice.

    Qualifies when the player plays a top/near-best move that leaves a Queen or
    Rook vulnerable to capture for insufficient material compensation, while
    maintaining a clear winning advantage or forced checkmate.
    """
    if board_before is None or played_move is None:
        return False

    perspective = chess.WHITE if color == "white" else chess.BLACK
    opponent = not perspective

    best_pov = best_score.pov(perspective)
    played_pov = played_score.pov(perspective)

    played_mate = played_pov.mate()
    played_cp = played_pov.score()

    # Must actually help win the match (clear advantage or forced win).
    is_winning = (played_mate is not None and played_mate > 0) or (
        played_cp is not None and played_cp >= 100
    )
    if not is_winning:
        return False

    # Verify the move is best or virtually best (<= 20 cp loss, no lost forced mate).
    best_mate = best_pov.mate()
    best_cp = best_pov.score()
    if best_mate is not None and best_mate > 0:
        if played_mate is None or played_mate <= 0:
            return False
    elif best_cp is not None and played_cp is not None and (best_cp - played_cp > 20):
        return False

    board_after = board_before.copy()
    captured_piece = board_before.piece_at(played_move.to_square)
    moved_piece = board_before.piece_at(played_move.from_square)
    board_after.push(played_move)

    if board_after.is_checkmate():
        return False

    # Case 1: The moved major piece itself is sacrificed onto an attacked square.
    if moved_piece is not None and moved_piece.piece_type in MAJOR_PIECES:
        moved_value = PIECE_VALUES[moved_piece.piece_type]
        captured_value = (
            PIECE_VALUES.get(captured_piece.piece_type, 0)
            if captured_piece is not None
            else 0
        )
        opp_attackers = board_after.attackers(opponent, played_move.to_square)
        if opp_attackers:
            defended = board_after.is_attacked_by(perspective, played_move.to_square)
            cheapest_opp = _cheapest_attacker_value(
                board_after, opponent, played_move.to_square
            )
            net_sacrifice = moved_value - captured_value
            if (
                not defended
                or (
                    cheapest_opp is not None
                    and cheapest_opp > 0
                    and cheapest_opp < moved_value
                )
                or net_sacrifice >= 2
            ):
                return True

    # Case 2: Another friendly major piece is left hanging / en prise on board_after.
    for sq in chess.SQUARES:
        piece = board_after.piece_at(sq)
        if (
            piece is None
            or piece.color != perspective
            or piece.piece_type not in MAJOR_PIECES
        ):
            continue
        if sq == played_move.to_square:
            continue
        if board_after.attackers(opponent, sq):
            piece_value = PIECE_VALUES[piece.piece_type]
            defended = board_after.is_attacked_by(perspective, sq)
            cheapest_opp = _cheapest_attacker_value(board_after, opponent, sq)
            if not defended or (
                cheapest_opp is not None
                and cheapest_opp > 0
                and cheapest_opp < piece_value
            ):
                return True

    return False


def is_piece_loss_without_equal_exchange(
    board_before: chess.Board | None,
    played_move: chess.Move | None,
) -> bool:
    """
    Return True if the played move loses a minor or major piece (>= 3 pawns)
    without capturing an equal-value piece in return.
    """
    if board_before is None or played_move is None:
        return False

    perspective = board_before.turn
    opponent = not perspective

    moved_piece = board_before.piece_at(played_move.from_square)
    captured_piece = board_before.piece_at(played_move.to_square)
    moved_val = PIECE_VALUES.get(moved_piece.piece_type, 0) if moved_piece else 0
    captured_val = PIECE_VALUES.get(captured_piece.piece_type, 0) if captured_piece else 0

    board_after = board_before.copy()
    board_after.push(played_move)

    # 1. Moved piece (>= 3) lands on an attacked square without equal compensation.
    if moved_val >= 3 and board_after.attackers(opponent, played_move.to_square):
        defended = board_after.is_attacked_by(perspective, played_move.to_square)
        cheapest_opp = _cheapest_attacker_value(
            board_after, opponent, played_move.to_square
        )
        if not defended and (moved_val - captured_val) >= 3:
            return True
        if (
            cheapest_opp is not None
            and cheapest_opp > 0
            and cheapest_opp < moved_val
            and (moved_val - cheapest_opp) > captured_val
        ):
            return True

    # 2. Another friendly piece (>= 3) is left hanging without equal capture.
    for sq in chess.SQUARES:
        if sq == played_move.to_square:
            continue
        piece = board_after.piece_at(sq)
        if piece is None or piece.color != perspective:
            continue
        piece_val = PIECE_VALUES.get(piece.piece_type, 0)
        if piece_val < 3:
            continue
        if board_after.attackers(opponent, sq):
            defended = board_after.is_attacked_by(perspective, sq)
            cheapest_opp = _cheapest_attacker_value(board_after, opponent, sq)
            if not defended and (piece_val - captured_val) >= 3:
                return True
            if (
                cheapest_opp is not None
                and cheapest_opp > 0
                and cheapest_opp < piece_val
                and (piece_val - cheapest_opp) > captured_val
            ):
                return True

    return False


def is_only_best_move(
    best_score,
    second_best_score,
    color: str,
    legal_moves_count: int = 2,
) -> bool:
    """
    Detect a 'great' move: the player found the sole best move on the board
    where the next-best alternative drops the evaluation sharply.
    """
    if legal_moves_count < 2 or second_best_score is None:
        return False

    perspective = chess.WHITE if color == "white" else chess.BLACK
    best_pov = best_score.pov(perspective)
    second_pov = second_best_score.pov(perspective)

    best_mate = best_pov.mate()
    second_mate = second_pov.mate()

    # Best move forces mate, while second-best does not.
    if best_mate is not None and best_mate > 0:
        return second_mate is None or second_mate <= 0

    # Best move avoids getting mated, while second-best gets mated.
    if second_mate is not None and second_mate < 0:
        return best_mate is None or best_mate > 0

    best_cp = best_pov.score()
    second_cp = second_pov.score()

    if best_cp is None or second_cp is None:
        return False

    return best_cp >= -50 and (best_cp - second_cp) >= 150


def classify_move(
    best_score,
    played_score,
    color,
    played_move_uci,
    best_move_uci,
    best_move_checkmates=False,
    played_move_checkmates=False,
    second_best_score=None,
    board_before=None,
    played_move=None,
    legal_moves_count=2,
):
    is_exact_best = played_move_uci == best_move_uci

    if is_winning_major_piece_sacrifice(
        board_before=board_before,
        played_move=played_move,
        best_score=best_score,
        played_score=played_score,
        color=color,
    ):
        perspective = chess.WHITE if color == "white" else chess.BLACK
        best_cp = best_score.pov(perspective).score()
        played_cp = played_score.pov(perspective).score()
        cpl = (
            0
            if is_exact_best
            else (
                max(0, best_cp - played_cp)
                if best_cp is not None and played_cp is not None
                else None
            )
        )
        return {
            "classification": "brilliant",
            "centipawn_loss": cpl,
            "mate_distance_loss": 0 if is_exact_best else None,
            "special": "major_piece_sacrifice",
        }

    if is_exact_best:
        if is_only_best_move(
            best_score=best_score,
            second_best_score=second_best_score,
            color=color,
            legal_moves_count=legal_moves_count,
        ):
            return {
                "classification": "great",
                "centipawn_loss": 0,
                "mate_distance_loss": 0,
                "special": "only_best_move",
            }

        return {
            "classification": "best",
            "centipawn_loss": 0,
            "mate_distance_loss": 0,
            "special": None,
        }

    perspective = chess.WHITE if color == "white" else chess.BLACK

    best = best_score.pov(perspective)
    played = played_score.pov(perspective)

    best_mate = best.mate()
    played_mate = played.mate()
    if best_move_checkmates and not played_move_checkmates:
        perspective = chess.WHITE if color == "white" else chess.BLACK

        played = played_score.pov(perspective)
        played_mate = played.mate()

        if played_mate is not None and played_mate > 0:
            return {
                "classification": "good",
                "centipawn_loss": None,
                "mate_distance_loss": played_mate,
                "special": "missed_faster_mate",
            }

        if played_mate is not None and played_mate < 0:
            return {
                "classification": "blunder",
                "centipawn_loss": None,
                "mate_distance_loss": None,
                "special": "allowed_forced_mate",
            }

        return {
            "classification": "missed_win",
            "centipawn_loss": None,
            "mate_distance_loss": None,
            "special": "missed_forced_mate",
        }
    # Handle positions involving forced checkmate.
    if best.is_mate() or played.is_mate():
        # The player had a forced win but lost it.
        if best_mate is not None and best_mate > 0:
            if played_mate is None:
                return {
                    "classification": "missed_win",
                    "centipawn_loss": None,
                    "mate_distance_loss": None,
                    "special": "lost_forced_mate",
                }

            if played_mate < 0:
                return {
                    "classification": "blunder",
                    "centipawn_loss": None,
                    "mate_distance_loss": None,
                    "special": "allowed_forced_mate",
                }

            # The player still has a forced win,
            # but may have missed a faster checkmate.
            return {
                "classification": "good",
                "centipawn_loss": None,
                "mate_distance_loss": max(0, played_mate - best_mate),
                "special": ("missed_faster_mate" if played_mate > best_mate else None),
            }

        # The best move did not allow a forced mate
        # against the player, but the played move does.
        if played_mate is not None and played_mate < 0:
            return {
                "classification": "blunder",
                "centipawn_loss": None,
                "mate_distance_loss": None,
                "special": "allowed_forced_mate",
            }

        # The player was already facing forced mate.
        # Check whether their move delays it or escapes it.
        if best_mate is not None and best_mate < 0:
            if played_mate is None or played_mate > 0:
                return {
                    "classification": "good",
                    "centipawn_loss": None,
                    "mate_distance_loss": None,
                    "special": "escaped_forced_mate",
                }

            survival_loss = max(0, abs(best_mate) - abs(played_mate))

            if survival_loss >= 3:
                classification = "blunder"
            elif survival_loss >= 2:
                classification = "mistake"
            elif survival_loss >= 1:
                classification = "inaccuracy"
            else:
                classification = "good"

            return {
                "classification": classification,
                "centipawn_loss": None,
                "mate_distance_loss": survival_loss,
                "special": None,
            }

        return {
            "classification": "good",
            "centipawn_loss": None,
            "mate_distance_loss": None,
            "special": None,
        }

    # Ordinary centipawn comparison.
    best_cp = best.score()
    played_cp = played.score()
    loss = max(0, best_cp - played_cp)

    piece_lost = is_piece_loss_without_equal_exchange(board_before, played_move)
    leads_to_losing = (
        (best_cp >= -50 and played_cp <= -150)
        or (best_cp >= 150 and played_cp <= 0)
        or (loss >= 350 and played_cp < 250)
    )

    if loss <= 10:
        classification = "excellent"
    elif loss <= 30:
        classification = "good"
    elif loss <= 75:
        classification = "inaccuracy"
    elif loss <= 150:
        classification = "mistake"
    elif (piece_lost and loss >= 180) or leads_to_losing:
        classification = "blunder"
    else:
        classification = "mistake"

    return {
        "classification": classification,
        "centipawn_loss": loss,
        "mate_distance_loss": None,
        "special": None,
    }


def calculate_expected_points(score, color, ply, board=None):

    # The player who just moved has delivered checkmate.
    if board is not None and board.is_checkmate():
        return 1.0

    perspective = chess.WHITE if color == "white" else chess.BLACK

    player_score = score.pov(perspective)

    mate = player_score.mate()

    if mate is not None:
        if mate > 0:
            return 1.0

        if mate < 0:
            return 0.0

        # Mate(0): opponent is checkmated.
        return 1.0

    wdl = player_score.wdl(model="sf", ply=ply)

    return (wdl.wins + 0.5 * wdl.draws) / 1000
