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