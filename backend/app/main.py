import asyncio
import sys
from fastapi.middleware.cors import CORSMiddleware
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
from app.services.player_analytics import PlayerAnalyticsService
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import User
from app.repositories.game_repository import GameRepository
from app.services.game_persistence import (
    GamePersistenceService,
    DuplicateGameError,
)
from app.services.coaching_insights import CoachingInsightsService
from sqlalchemy import select
from fastapi import Query
from app.models import Game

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

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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

@app.post("/api/v1/analysis/chesscom-game")
async def analyze_chesscom_game(
    request: GameAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        # 1. Extract the Chess.com game ID.
        game_id = extract_game_id(request.game_url)

        # 2. Check whether this user already imported the game.
        existing_game = GameRepository.find_existing_game(
            db=db,
            user_id=current_user.id,
            platform="chess.com",
            external_id=game_id,
        )

        if existing_game:
            return {
                "game_id": game_id,
                "database_game_id": str(existing_game.id),
                "source": "chess.com",
                "status": "already_imported",
                "analysis_status": existing_game.analysis_status,
                "saved_move_records": len(existing_game.move_analyses),
            }

        # 3. Fetch the PGN.
        pgn = await fetch_game_pgn(
            username=request.username,
            game_id=game_id,
        )

        # 4. Analyze the game using Stockfish.
        analyzer = GameAnalyzer(stockfish)

        result = await run_in_threadpool(
            analyzer.analyze_game,
            pgn,
            request.depth,
        )

        # 5. Persist the analysis for the authenticated user.
        persistence_result = GamePersistenceService.save_analyzed_game(
            db=db,
            user_id=current_user.id,
            platform="chess.com",
            external_id=game_id,
            pgn=pgn,
            analysis_result=result,
        )

        # 6. Preserve the existing analysis response.
        result["game_id"] = game_id
        result["source"] = "chess.com"
        result["database_game_id"] = persistence_result["game_id"]
        result["persistence_status"] = persistence_result["status"]

        return result

    except DuplicateGameError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )

    except ChessComImportError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Game analysis failed: {exc}",
        )

@app.get("/api/v1/games")
def list_games(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    statement = (
        select(Game)
        .where(Game.user_id == current_user.id)
        .order_by(Game.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    games = db.scalars(statement).all()

    return {
        "items": [
            {
                "id": str(game.id),
                "platform": game.platform,
                "external_id": game.external_id,
                "white_player": game.white_player,
                "black_player": game.black_player,
                "result": game.result,
                "eco": game.eco,
                "opening": game.opening,
                "analysis_status": game.analysis_status,
                "total_moves": game.total_moves,
                "created_at": game.created_at,
                "analyzed_at": game.analyzed_at,
            }
            for game in games
        ],
        "limit": limit,
        "offset": offset,
    }


@app.get("/api/v1/games/{game_id}")
def get_game(
    game_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    statement = (
        select(Game)
        .options(selectinload(Game.move_analyses))
        .where(
            Game.id == game_id,
            Game.user_id == current_user.id,
        )
    )

    game = db.scalar(statement)

    if game is None:
        raise HTTPException(
            status_code=404,
            detail="Game not found.",
        )

    return {
        "id": str(game.id),
        "platform": game.platform,
        "external_id": game.external_id,
        "white_player": game.white_player,
        "black_player": game.black_player,
        "result": game.result,
        "eco": game.eco,
        "opening": game.opening,
        "analysis_status": game.analysis_status,
        "total_moves": game.total_moves,
        "statistics": game.statistics,
        "created_at": game.created_at,
        "analyzed_at": game.analyzed_at,
        "move_analyses": [
            {
                "ply": move.ply,
                "move_number": move.move_number,
                "color": move.color,
                "fen_before": move.fen_before,
                "fen_after": move.fen_after,
                "played_move": move.played_move,
                "played_move_uci": move.played_move_uci,
                "best_move": move.best_move,
                "best_move_uci": move.best_move_uci,
                "evaluation": move.evaluation,
                "mate": move.mate,
                "classification": move.classification,
                "centipawn_loss": move.centipawn_loss,
                "mate_distance_loss": move.mate_distance_loss,
                "expected_points_loss": move.expected_points_loss,
                "game_phase": move.game_phase,
                "phase_score": move.phase_score,
                "special": move.special,
                "principal_variation": move.principal_variation,
                "is_checkmate": move.is_checkmate,
                "engine_depth": move.engine_depth,
            }
            for move in game.move_analyses
        ],
    }

@app.get("/api/v1/players/{username}/analytics")
def get_player_analytics(
    username: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        analytics = PlayerAnalyticsService.get_player_analytics(
            db=db,
            user_id=current_user.id,
            username=username,
            platform="chess.com",
        )

        if analytics["games_analyzed"] == 0:
            raise HTTPException(
                status_code=404,
                detail=f"No analyzed games found for player '{username}'.",
            )

        return analytics

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Player analytics failed: {exc}",
        )


@app.get("/api/v1/players/{username}/insights")
def get_player_insights(
    username: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        # Fetch the player's persisted performance analytics.
        analytics = PlayerAnalyticsService.get_player_analytics(
            db=db,
            user_id=current_user.id,
            username=username,
            platform="chess.com",
        )

        if analytics["games_analyzed"] == 0:
            raise HTTPException(
                status_code=404,
                detail="No analyzed games found for this player.",
            )

        # Convert analytics into coaching recommendations.
        insights = CoachingInsightsService.generate_insights(
            analytics
        )

        return {
            "username": username,
            "platform": "chess.com",
            "analytics": analytics,
            "coaching": insights,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Coaching insights failed: {exc}",
        )
