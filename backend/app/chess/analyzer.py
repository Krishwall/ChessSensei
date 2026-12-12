import chess
import chess.pgn
import chess.engine
from app.chess.game_context import get_game_context
from io import StringIO
from app.chess.game_statistics import calculate_game_statistics
from app.chess.opening_detector import detect_opening
from app.chess.classifier import (
    classify_move,
    calculate_expected_points
)

class GameAnalyzer:

    def __init__(self, stockfish):
        self.stockfish = stockfish

    def evaluate(self, board, depth=15):

        info = self.stockfish.analyze_board(board, depth)

        score = info["score"].white()
        best_move = info.get("pv", [None])[0]

        mate = score.mate()

        if mate is None:
            wdl = score.wdl(
                model="sf",
                ply=board.ply()
            )

            expected_points = (
                wdl.wins + 0.5 * wdl.draws
            ) / 1000

            wdl_data = {
                "wins": wdl.wins,
                "draws": wdl.draws,
                "losses": wdl.losses
            }

            evaluation = score.score() / 100

        else:
            expected_points = (
                1.0 if mate > 0
                else 0.0 if mate < 0
                else 0.5
            )

            wdl_data = None
            evaluation = None

        return {
            "evaluation": evaluation,
            "mate": mate,
            "evaluation_type": (
                "mate" if mate is not None
                else "centipawn"
            ),
            "wdl": wdl_data,
            "expected_points": expected_points,
            "best_move": (
                board.san(best_move)
                if best_move else None
            ),
            "best_move_uci": (
                best_move.uci()
                if best_move else None
            ),
            "principal_variation": [
                move.uci()
                for move in info.get("pv", [])
            ],
            "depth": info.get("depth")
        }

    def analyze_game(self, pgn_text, depth=15):
        

        from app.chess.classifier import classify_move

        game = chess.pgn.read_game(StringIO(pgn_text))


        if game is None:
            raise ValueError("Invalid PGN.")

        if game.errors:
            raise ValueError(f"PGN errors: {game.errors}")

        if game.headers.get("Variant", "Standard") != "Standard":
            raise ValueError("Only standard chess is supported.")

        opening_info = detect_opening(game)
        board = game.board()
        move_analyses = []

        for move in game.mainline_moves():
            move_number = board.fullmove_number
            color = "white" if board.turn else "black"
            fen_before = board.fen()
            game_context = get_game_context(board)
            before = self.evaluate(board, depth)

            best_move_uci = before["best_move_uci"]
            played_move_san = board.san(move)
            played_move_uci = move.uci()

            best_move = (
                chess.Move.from_uci(best_move_uci)
                if best_move_uci else None
            )

            if best_move is None:
                raise ValueError("No best move found for non-terminal position.")

            best_board = board.copy()
            best_board.push(best_move)

            played_board = board.copy()
            played_board.push(move)

            best_info = self.stockfish.analyze_board(best_board, depth)
            played_info = self.stockfish.analyze_board(played_board, depth)

            best_score = best_info["score"]
            played_score = played_info["score"]

            best_expected_points = calculate_expected_points(
            best_score,
            color,
            best_board.ply(),
            best_board
        )

            played_expected_points = calculate_expected_points(
                played_score,
                color,
                played_board.ply(),
                played_board
            )

            expected_points_loss = max(
                0.0,
                best_expected_points - played_expected_points
            )

            classification = classify_move(
                best_score,
                played_score,
                color,
                played_move_uci,
                best_move_uci,  
                best_move_checkmates=best_board.is_checkmate(),
    played_move_checkmates=played_board.is_checkmate()
            )

            board.push(move)

            after = self.evaluate(board, depth)

            move_analyses.append({
                "move_number": move_number,
                "color": color,


                "fen_before": fen_before,
                "fen_after": board.fen(),
                "played_move": played_move_san,
                "best_expected_points": round(best_expected_points, 4),
                "played_expected_points": round(played_expected_points, 4),
                "expected_points_loss": round(expected_points_loss, 4),
                "played_move_uci": played_move_uci,
                "evaluation_before": before,
                "evaluation_after": after,
                "best_move": before["best_move"],
                "classification": classification["classification"],
                "centipawn_loss": classification["centipawn_loss"],
                "mate_distance_loss": classification["mate_distance_loss"],
                "special": classification["special"],
                "game_phase": game_context["phase"],
                "phase_score": game_context["phase_score"],
                "fullmove_number": game_context["fullmove_number"],
            })

        game_statistics = calculate_game_statistics(move_analyses)

        return {
            "headers": dict(game.headers),
            "opening": opening_info,
            "statistics": game_statistics,
            "move_analyses": move_analyses,
                }