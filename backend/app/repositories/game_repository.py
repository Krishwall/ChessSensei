
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Game, MoveAnalysis


class GameRepository:

    @staticmethod
    def find_existing_game(
        db: Session,
        user_id,
        platform: str,
        external_id: str,
    ):
        """
        Find an already imported game for a user.
        """

        statement = select(Game).where(
            Game.user_id == user_id,
            Game.platform == platform,
            Game.external_id == external_id,
        )

        return db.scalar(statement)

    @staticmethod
    def create_game(
        db: Session,
        user_id,
        platform: str,
        external_id: str | None,
        pgn: str,
        analysis_result: dict,
    ) -> Game:

        headers = analysis_result.get("headers", {})
        opening = analysis_result.get("opening", {})

        game = Game(
            user_id=user_id,
            platform=platform,
            external_id=external_id,
            white_player=headers.get("White", "Unknown"),
            black_player=headers.get("Black", "Unknown"),
            result=headers.get("Result"),
            pgn=pgn,
            eco=opening.get("eco"),
            opening=(
                f"{opening['name']}: {opening['variation']}"
                if opening.get("name") and opening.get("variation")
                else opening.get("name")
            ),
            analysis_status="completed",
            total_moves=len(
                analysis_result.get("move_analyses", [])
            ),
            statistics=analysis_result.get("statistics"),
        )

        db.add(game)

        # Assigns the database-generated identity.
        # Does NOT commit the transaction.
        db.flush()

        return game

    @staticmethod
    def create_move_analyses(
        db: Session,
        game_id,
        move_analyses: list[dict],
    ):

        records = []

        for move in move_analyses:

            color = move["color"]
            move_number = move["move_number"]

            # White move 1 = ply 1
            # Black move 1 = ply 2
            ply = (
                (move_number - 1) * 2
                + (1 if color == "white" else 2)
            )

            evaluation_before = move.get(
                "evaluation_before", {}
            )

            record = MoveAnalysis(
                game_id=game_id,
                ply=ply,
                move_number=move_number,
                color=color,

                fen_before=move["fen_before"],
                fen_after=move["fen_after"],

                played_move=move["played_move"],
                played_move_uci=move["played_move_uci"],

                best_move=move.get("best_move"),
                best_move_uci=move.get(
                    "best_move_uci",
                    evaluation_before.get("best_move_uci"),
                ),

                evaluation=evaluation_before.get("evaluation"),
                mate=evaluation_before.get("mate"),

                classification=move["classification"],

                centipawn_loss=move.get("centipawn_loss"),
                mate_distance_loss=move.get("mate_distance_loss"),
                expected_points_loss=move.get(
                    "expected_points_loss"
                ),

                game_phase=move.get("game_phase"),
                phase_score=move.get("phase_score"),

                special=move.get("special"),

                principal_variation=evaluation_before.get(
                    "principal_variation"
                ),

                is_checkmate=move.get("is_checkmate", False),

                engine_depth=evaluation_before.get("depth"),
                coach_feedback=move.get("coach_feedback"),
            )

            records.append(record)

        db.add_all(records)

        # Flush sends inserts to PostgreSQL without committing.
        db.flush()

        return records
