import os
import chess
import chess.engine
from threading import Lock
from pathlib import Path


ENGINE_PATH = Path(
    os.getenv(
        "STOCKFISH_PATH",
        "engines/stockfish/stockfish-windows-x86-64-universal.exe"
    )
)


class StockfishEngine:

    def __init__(self):
        self.engine = None
        self.lock=Lock()

    def start(self):
        if not ENGINE_PATH.exists():
            raise FileNotFoundError(
                f"Stockfish executable not found: {ENGINE_PATH}"
            )

        self.engine = chess.engine.SimpleEngine.popen_uci(
            str(ENGINE_PATH.resolve())
        )

        self.engine.configure({
            "Threads": 2,
            "Hash": 256
        })

    def stop(self):
        if self.engine:
            self.engine.quit()
            self.engine = None

    def analyze_board(self, board, depth=15):

        if self.engine is None:
            raise RuntimeError("Stockfish engine is not running.")

        with self.lock:
            info = self.engine.analyse(
                board,
                chess.engine.Limit(depth=depth)
            )

        return info

    def analyze_board_multipv(self, board, depth=15, multipv=2):

        if self.engine is None:
            raise RuntimeError("Stockfish engine is not running.")

        with self.lock:
            info = self.engine.analyse(
                board,
                chess.engine.Limit(depth=depth),
                multipv=multipv,
            )

        if isinstance(info, list):
            return info
        return [info]
    
    def analyze_position(
        self,
        fen: str,
        depth: int = 15
    ):

        if self.engine is None:
            raise RuntimeError("Stockfish engine is not running.")

        board = chess.Board(fen)

        if not board.is_valid():
            raise ValueError("Invalid chess position.")

        info = self.analyze_board(board, depth)

        score = info["score"].white()

        best_move = info.get("pv", [None])[0]

        return {
            "fen": fen,
            "evaluation": score.score(mate_score=100000) / 100,
            "mate": score.mate(),
            "best_move": (
                board.san(best_move)
                if best_move else None
            ),
            "best_move_uci": (
                best_move.uci()
                if best_move else None
            ),
            "depth": info.get("depth"),
            "principal_variation": [
                move.uci()
                for move in info.get("pv", [])
            ]
        }
