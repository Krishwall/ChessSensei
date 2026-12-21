import asyncio
import logging
import os
import sys
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.orm import Session, selectinload
from starlette.concurrency import run_in_threadpool

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from app.auth import get_current_user
from app.chess.analyzer import GameAnalyzer
from app.chess.engine import StockfishEngine
from app.database import engine, get_db
from app.models import Game, MoveAnalysis, User
from app.repositories.game_repository import GameRepository
from app.schemas import (
    GameAnalysisRequest,
    PgnGameAnalysisRequest,
    PositionAnalysisRequest,
)
from app.services.chesscom import (
    ChessComImportError,
    extract_game_id,
    fetch_game_pgn,
)
from app.services.coaching_insights import CoachingInsightsService
from app.services.game_persistence import (
    DuplicateGameError,
    GamePersistenceService,
)
from app.services.gemini_coach import GeminiCoachService
from app.services.player_analytics import PlayerAnalyticsService

logger = logging.getLogger(__name__)
stockfish = StockfishEngine()


def _ensure_coach_column():
    """Ensure coach_feedback column exists if migrations have not been applied yet."""
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE move_analyses "
                    "ADD COLUMN IF NOT EXISTS coach_feedback TEXT"
                )
            )
    except Exception as exc:
        logger.debug("Skipping automatic coach_feedback column check: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    _ensure_coach_column()
    stockfish.start()
    yield
    stockfish.stop()


app = FastAPI(
    title="ChessSensei API",
    version="0.3.0",
    lifespan=lifespan,
)

def _parse_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "*").strip()
    if not raw or raw == "*":
        return ["*"]
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


def _parse_cors_origin_regex() -> str | None:
    explicit = os.getenv("CORS_ORIGIN_REGEX", "").strip()
    if explicit:
        return explicit
    # Allow Vercel preview/production subdomains automatically unless wildcard is active
    if _parse_cors_origins() != ["*"]:
        return r"https://.*\.vercel\.app"
    return None


cors_origins = _parse_cors_origins()
cors_origin_regex = _parse_cors_origin_regex()

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=cors_origin_regex,
    allow_credentials=cors_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _move_dict_for_coach(move: dict, ply: int) -> dict:
    eval_before = move.get("evaluation_before") or {}
    return {
        "ply": ply,
        "move_number": move["move_number"],
        "color": move["color"],
        "fen_before": move["fen_before"],
        "fen_after": move["fen_after"],
        "played_move": move["played_move"],
        "best_move": move.get("best_move"),
        "evaluation": eval_before.get("evaluation"),
        "mate": eval_before.get("mate"),
        "classification": move.get("classification"),
        "centipawn_loss": move.get("centipawn_loss"),
        "mate_distance_loss": move.get("mate_distance_loss"),
        "game_phase": move.get("game_phase"),
        "special": move.get("special"),
        "principal_variation": eval_before.get("principal_variation"),
    }


def _orm_move_for_coach(move: MoveAnalysis) -> dict:
    return {
        "ply": move.ply,
        "move_number": move.move_number,
        "color": move.color,
        "fen_before": move.fen_before,
        "fen_after": move.fen_after,
        "played_move": move.played_move,
        "best_move": move.best_move,
        "evaluation": move.evaluation,
        "mate": move.mate,
        "classification": move.classification,
        "centipawn_loss": move.centipawn_loss,
        "mate_distance_loss": move.mate_distance_loss,
        "game_phase": move.game_phase,
        "special": move.special,
        "principal_variation": move.principal_variation,
    }


async def _attach_gemini_coaching(analysis_result: dict) -> None:
    if not GeminiCoachService.is_configured():
        return

    move_analyses = analysis_result.get("move_analyses") or []
    if not move_analyses:
        return

    payloads = []
    for move in move_analyses:
        ply = (move["move_number"] - 1) * 2 + (1 if move["color"] == "white" else 2)
        payloads.append(_move_dict_for_coach(move, ply))

    coached = await GeminiCoachService.explain_moves_batch(payloads)
    by_ply = {item["ply"]: item for item in coached}

    for move in move_analyses:
        ply = (move["move_number"] - 1) * 2 + (1 if move["color"] == "white" else 2)
        entry = by_ply.get(ply)
        if entry and entry.get("source") in ("gemini", "book_theory"):
            move["coach_feedback"] = entry["feedback"]

@app.get("/health")
async def health_check(response: Response):
    engine_ready = stockfish.engine is not None
    if not engine_ready:
        response.status_code = 503
        return {"status": "unhealthy", "stockfish": False}
    return {"status": "healthy", "stockfish": True}
@app.get("/")
def root():
    return {
        "name": "ChessSensei",
        "status": "running",
        "gemini_configured": GeminiCoachService.is_configured(),
    }


@app.post("/api/v1/analysis/position")
def analyze_position(request: PositionAnalysisRequest):
    try:
        return stockfish.analyze_position(request.fen, request.depth)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(500, str(exc))


@app.post("/api/v1/analysis/chesscom-game")
async def analyze_chesscom_game(
    request: GameAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        game_id = extract_game_id(request.game_url)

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

        pgn = await fetch_game_pgn(
            username=request.username,
            game_id=game_id,
        )

        analyzer = GameAnalyzer(stockfish)
        result = await run_in_threadpool(
            analyzer.analyze_game,
            pgn,
            request.depth,
        )

        if request.include_ai_coaching:
            await _attach_gemini_coaching(result)

        persistence_result = GamePersistenceService.save_analyzed_game(
            db=db,
            user_id=current_user.id,
            platform="chess.com",
            external_id=game_id,
            pgn=pgn,
            analysis_result=result,
        )

        result["game_id"] = game_id
        result["source"] = "chess.com"
        result["database_game_id"] = persistence_result["game_id"]
        result["persistence_status"] = persistence_result["status"]
        result["ai_configured"] = GeminiCoachService.is_configured()

        return result

    except DuplicateGameError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ChessComImportError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Game analysis failed: {exc}")


@app.post("/api/v1/analysis/pgn-game")
async def analyze_pgn_game(
    request: PgnGameAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        analyzer = GameAnalyzer(stockfish)
        result = await run_in_threadpool(
            analyzer.analyze_game,
            request.pgn,
            request.depth,
        )

        if request.include_ai_coaching:
            await _attach_gemini_coaching(result)

        persistence_result = GamePersistenceService.save_analyzed_game(
            db=db,
            user_id=current_user.id,
            platform="pgn",
            external_id=None,
            pgn=request.pgn,
            analysis_result=result,
        )

        result["source"] = "pgn"
        result["database_game_id"] = persistence_result["game_id"]
        result["persistence_status"] = persistence_result["status"]
        result["ai_configured"] = GeminiCoachService.is_configured()
        return result

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PGN analysis failed: {exc}")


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
                "statistics": game.statistics,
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
        raise HTTPException(status_code=404, detail="Game not found.")

    return {
        "id": str(game.id),
        "platform": game.platform,
        "external_id": game.external_id,
        "white_player": game.white_player,
        "black_player": game.black_player,
        "result": game.result,
        "pgn": game.pgn,
        "eco": game.eco,
        "opening": game.opening,
        "analysis_status": game.analysis_status,
        "total_moves": game.total_moves,
        "statistics": game.statistics,
        "ai_configured": GeminiCoachService.is_configured(),
        "created_at": game.created_at,
        "analyzed_at": game.analyzed_at,
        "move_analyses": [
            {
                "id": str(move.id),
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
                "coach_feedback": move.coach_feedback,
            }
            for move in game.move_analyses
        ],
    }


@app.delete("/api/v1/games/{game_id}")
def delete_game(
    game_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    statement = select(Game).where(
        Game.id == game_id,
        Game.user_id == current_user.id,
    )
    game = db.scalar(statement)
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found.")

    db.delete(game)
    db.commit()
    return {"deleted": True, "game_id": str(game_id)}


@app.post("/api/v1/games/{game_id}/moves/{ply}/explain")
async def explain_game_move(
    game_id: UUID,
    ply: int,
    force: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    statement = (
        select(MoveAnalysis)
        .join(Game, MoveAnalysis.game_id == Game.id)
        .where(
            Game.id == game_id,
            Game.user_id == current_user.id,
            MoveAnalysis.ply == ply,
        )
    )
    move = db.scalar(statement)
    if move is None:
        raise HTTPException(status_code=404, detail="Move analysis not found.")

    if move.coach_feedback and not force:
        return {
            "ply": move.ply,
            "coach_feedback": move.coach_feedback,
            "cached": True,
            "source": "gemini",
            "ai_configured": GeminiCoachService.is_configured(),
        }

    result = await GeminiCoachService.explain_move(_orm_move_for_coach(move))

    if result["source"] == "gemini":
        move.coach_feedback = result["feedback"]
        db.commit()

    return {
        "ply": move.ply,
        "coach_feedback": result["feedback"],
        "cached": False,
        "source": result["source"],
        "ai_configured": result["ai_configured"],
    }


@app.post("/api/v1/games/{game_id}/coach")
async def coach_all_game_moves(
    game_id: UUID,
    force: bool = Query(default=False),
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
        raise HTTPException(status_code=404, detail="Game not found.")

    target_moves = [
        move for move in game.move_analyses if force or not move.coach_feedback
    ]

    move_map = {move.ply: move for move in game.move_analyses}

    if target_moves:
        payloads = [_orm_move_for_coach(m) for m in target_moves]
        results = await GeminiCoachService.explain_moves_batch(payloads)

        updated = False
        generated_by_ply = {}
        for item in results:
            ply = item["ply"]
            generated_by_ply[ply] = item
            if item["source"] in ("gemini", "book_theory") and ply in move_map:
                move_map[ply].coach_feedback = item["feedback"]
                updated = True

        if updated:
            db.commit()
    else:
        generated_by_ply = {}

    response_moves = []
    for move in game.move_analyses:
        if move.ply in generated_by_ply:
            entry = generated_by_ply[move.ply]
            response_moves.append(
                {
                    "ply": move.ply,
                    "coach_feedback": entry["feedback"],
                    "source": entry["source"],
                }
            )
        else:
            response_moves.append(
                {
                    "ply": move.ply,
                    "coach_feedback": move.coach_feedback,
                    "source": "gemini" if move.coach_feedback else "none",
                }
            )

    return {
        "game_id": str(game.id),
        "coached_count": len(response_moves),
        "ai_configured": GeminiCoachService.is_configured(),
        "moves": response_moves,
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

        insights = CoachingInsightsService.generate_insights(analytics)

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
