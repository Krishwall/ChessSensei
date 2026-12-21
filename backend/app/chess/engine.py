import os
import shutil
import sys
from pathlib import Path
from threading import Lock

import chess
import chess.engine

BASE_DIR = Path(__file__).resolve().parents[2]


def resolve_engine_path() -> Path:
    """
    Resolve the Stockfish binary path across Windows (local) and Linux (Render).
    """
    configured = os.getenv("STOCKFISH_PATH", "").strip()
    if configured:
        candidate = Path(configured)
        if candidate.exists():
            return candidate
        rel_candidate = BASE_DIR / configured
        if rel_candidate.exists():
            return rel_candidate
        which_path = shutil.which(configured)
        if which_path:
            return Path(which_path)
        return candidate

    if sys.platform == "win32":
        return BASE_DIR / "engines" / "stockfish" / "stockfish-windows-x86-64-universal.exe"

    linux_candidates = [
        shutil.which("stockfish"),
        "/usr/games/stockfish",
        "/usr/bin/stockfish",
        "/usr/local/bin/stockfish",
        str(BASE_DIR / "engines" / "stockfish" / "stockfish"),
    ]
    for item in linux_candidates:
        if item and Path(item).exists():
            return Path(item)

    return Path("/usr/games/stockfish")


def _default_threads() -> int:
    default = "1" if os.getenv("RENDER") else "2"
    return max(1, int(os.getenv("STOCKFISH_THREADS", default)))


def _default_hash_mb() -> int:
    default = "64" if os.getenv("RENDER") else "256"
    return max(16, int(os.getenv("STOCKFISH_HASH", default)))


class StockfishEngine:
    def __init__(self):
        self.engine = None
        self.lock = Lock()

    def start(self):
        engine_path = resolve_engine_path()
        if not engine_path.exists():
            raise FileNotFoundError(f"Stockfish executable not found: {engine_path}")

        self.engine = chess.engine.SimpleEngine.popen_uci(str(engine_path.resolve()))

        self.engine.configure(
            {
                "Threads": _default_threads(),
                "Hash": _default_hash_mb(),
            }
        )

    def stop(self):
        if self.engine:
            try:
                self.engine.quit()
            finally:
                self.engine = None

    def analyze_board(self, board, depth=15):
        if self.engine is None:
            raise RuntimeError("Stockfish engine is not running.")

        with self.lock:
            info = self.engine.analyse(board, chess.engine.Limit(depth=depth))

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

    def analyze_position(self, fen: str, depth: int = 15):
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
            "best_move": (board.san(best_move) if best_move else None),
            "best_move_uci": (best_move.uci() if best_move else None),
            "depth": info.get("depth"),
            "principal_variation": [move.uci() for move in info.get("pv", [])],
        }
