import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(
        asyncio.WindowsProactorEventLoopPolicy()
    )
import chess.engine

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException

from app.schemas import PositionAnalysisRequest
from app.chess.engine import StockfishEngine

from starlette.concurrency import run_in_threadpool

from app.schemas import GameAnalysisRequest
from app.chess.analyzer import GameAnalyzer

from app.services.chesscom import (
    extract_game_id,
    fetch_game_pgn,
    ChessComImportError
)


stockfish = StockfishEngine()


@asynccontextmanager
async def lifespan(app: FastAPI):
    stockfish.start()
    yield
    stockfish.stop()


app = FastAPI(
    title="ChessSensei API",
    version="0.2.0",
    lifespan=lifespan
)


@app.get("/")
def root():
    return {"name": "ChessSensei", "status": "running"}


@app.post("/api/v1/analysis/position")
def analyze_position(request: PositionAnalysisRequest):

    try:
        return stockfish.analyze_position(
            request.fen,
            request.depth
        )

    except ValueError as exc:
        raise HTTPException(400, str(exc))

    except Exception as exc:
        raise HTTPException(500, str(exc))

@app.post("/api/v1/analysis/chesscom-game")
async def analyze_chesscom_game(request: GameAnalysisRequest):

    try:
        game_id = extract_game_id(request.game_url)

        pgn = await fetch_game_pgn(
            username=request.username,
            game_id=game_id
        )

        analyzer = GameAnalyzer(stockfish)

        result = await run_in_threadpool(
            analyzer.analyze_game,
            pgn,
            request.depth
        )

        result["game_id"] = game_id
        result["source"] = "chess.com"

        return result

    except ChessComImportError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Game analysis failed: {exc}"
        )