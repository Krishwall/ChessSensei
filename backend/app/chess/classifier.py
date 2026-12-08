import chess


def classify_move(
    best_score,
    played_score,
    color,
    played_move_uci,
    best_move_uci,
    best_move_checkmates=False,
    played_move_checkmates=False
):
    if played_move_uci == best_move_uci:
        return {
            "classification": "best",
            "centipawn_loss": 0,
            "mate_distance_loss": 0,
            "special": None
        }

    perspective = (
        chess.WHITE if color == "white"
        else chess.BLACK
    )

    best = best_score.pov(perspective)
    played = played_score.pov(perspective)

    best_mate = best.mate()
    played_mate = played.mate()
    if best_move_checkmates and not played_move_checkmates:

        perspective = (
            chess.WHITE if color == "white"
            else chess.BLACK
        )

        played = played_score.pov(perspective)
        played_mate = played.mate()

        if played_mate is not None and played_mate > 0:
            return {
                "classification": "good",
                "centipawn_loss": None,
                "mate_distance_loss": played_mate,
                "special": "missed_faster_mate"
            }

        if played_mate is not None and played_mate < 0:
            return {
                "classification": "blunder",
                "centipawn_loss": None,
                "mate_distance_loss": None,
                "special": "allowed_forced_mate"
            }

        return {
            "classification": "missed_win",
            "centipawn_loss": None,
            "mate_distance_loss": None,
            "special": "missed_forced_mate"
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
                    "special": "lost_forced_mate"
                }

            if played_mate < 0:
                return {
                    "classification": "blunder",
                    "centipawn_loss": None,
                    "mate_distance_loss": None,
                    "special": "allowed_forced_mate"
                }

            # The player still has a forced win,
            # but may have missed a faster checkmate.
            return {
                "classification": "good",
                "centipawn_loss": None,
                "mate_distance_loss": max(
                    0, played_mate - best_mate
                ),
                "special": (
                    "missed_faster_mate"
                    if played_mate > best_mate
                    else None
                )
            }

        # The best move did not allow a forced mate
        # against the player, but the played move does.
        if played_mate is not None and played_mate < 0:
            return {
                "classification": "blunder",
                "centipawn_loss": None,
                "mate_distance_loss": None,
                "special": "allowed_forced_mate"
            }

        # The player was already facing forced mate.
        # Check whether their move delays it or escapes it.
        if best_mate is not None and best_mate < 0:

            if played_mate is None or played_mate > 0:
                return {
                    "classification": "good",
                    "centipawn_loss": None,
                    "mate_distance_loss": None,
                    "special": "escaped_forced_mate"
                }

            survival_loss = max(
                0, abs(best_mate) - abs(played_mate)
            )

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
                "special": None
            }

        return {
            "classification": "good",
            "centipawn_loss": None,
            "mate_distance_loss": None,
            "special": None
        }

    # Ordinary centipawn comparison.
    loss = max(
        0,
        best.score() - played.score()
    )

    if loss <= 10:
        classification = "excellent"
    elif loss <= 30:
        classification = "good"
    elif loss <= 75:
        classification = "inaccuracy"
    elif loss <= 150:
        classification = "mistake"
    else:
        classification = "blunder"

    return {
        "classification": classification,
        "centipawn_loss": loss,
        "mate_distance_loss": None,
        "special": None
    }

def calculate_expected_points(score, color, ply, board=None):

    # The player who just moved has delivered checkmate.
    if board is not None and board.is_checkmate():
        return 1.0

    perspective = (
        chess.WHITE if color == "white"
        else chess.BLACK
    )

    player_score = score.pov(perspective)

    mate = player_score.mate()

    if mate is not None:

        if mate > 0:
            return 1.0

        if mate < 0:
            return 0.0

        # Mate(0): opponent is checkmated.
        return 1.0

    wdl = player_score.wdl(
        model="sf",
        ply=ply
    )

    return (
        wdl.wins + 0.5 * wdl.draws
    ) / 1000