
from sqlalchemy.orm import Session

from app.repositories.game_repository import GameRepository


class DuplicateGameError(Exception):
    """Raised when a game has already been imported."""


class InvalidAnalysisResultError(Exception):
    """Raised when the analysis result is incomplete."""


class GamePersistenceService:

    
    @staticmethod
    def save_analyzed_game(
        db: Session,
        user_id,
        platform: str,
        external_id: str | None,
        pgn: str,
        analysis_result: dict,
    ):
        if not pgn or not pgn.strip():
            raise InvalidAnalysisResultError("PGN cannot be empty.")

        if not isinstance(analysis_result, dict):
            raise InvalidAnalysisResultError("Analysis result must be a dictionary.")

        move_analyses = analysis_result.get("move_analyses")

        if not isinstance(move_analyses, list):
            raise InvalidAnalysisResultError("move_analyses must be a list.")

        if not analysis_result.get("headers"):
            raise InvalidAnalysisResultError("Analysis headers are missing.")

        try:
            if external_id is not None:
                existing = GameRepository.find_existing_game(
                    db, user_id, platform, external_id
                )

                if existing:
                    raise DuplicateGameError(
                        f"Game {external_id} has already been imported."
                    )

            game = GameRepository.create_game(
                db=db,
                user_id=user_id,
                platform=platform,
                external_id=external_id,
                pgn=pgn,
                analysis_result=analysis_result,
            )

            move_records = GameRepository.create_move_analyses(
                db=db,
                game_id=game.id,
                move_analyses=move_analyses,
            )

            result = {
                "game_id": str(game.id),
                "saved_moves": len(move_records),
                "status": "completed",
            }

            db.commit()
            return result

        except Exception:
            db.rollback()
            raise

