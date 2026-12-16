
from collections import Counter, defaultdict

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Game


class PlayerAnalyticsService:

    @staticmethod
    def get_player_analytics(
        db: Session,
        user_id,
        username: str,
        platform: str = "chess.com",
    ):
        normalized_username = username.lower()

        statement = (
            select(Game)
            .options(selectinload(Game.move_analyses))
            .where(
                Game.user_id == user_id,
                Game.platform == platform,
                Game.analysis_status == "completed",
                or_(
                    func.lower(Game.white_player) == normalized_username,
                    func.lower(Game.black_player) == normalized_username,
                ),
            )
            .order_by(Game.created_at.asc())
        )

        games = db.scalars(statement).unique().all()

        classification_counts = Counter()
        phase_data = defaultdict(
            lambda: {
                "moves": 0,
                "total_cpl": 0.0,
                "cpl_count": 0,
                "blunders": 0,
                "mistakes": 0,
                "inaccuracies": 0,
            }
        )

        all_cpl = []
        all_epl = []

        wins = draws = losses = 0
        total_player_moves = 0
        recent_games = []
        opening_counts = Counter()

        for game in games:
            is_white = (
                (game.white_player or "").lower()
                == normalized_username
            )

            is_black = (
                (game.black_player or "").lower()
                == normalized_username
            )

            if is_white == is_black:
                continue

            player_color = "white" if is_white else "black"

            player_moves = [
                move
                for move in game.move_analyses
                if move.color == player_color
            ]

            total_player_moves += len(player_moves)

            game_cpl = []
            game_blunders = 0

            for move in player_moves:
                classification = (
                    move.classification or "unclassified"
                ).lower()

                classification_counts[classification] += 1

                if classification == "blunder":
                    game_blunders += 1

                if move.centipawn_loss is not None:
                    cpl = float(move.centipawn_loss)
                    all_cpl.append(cpl)
                    game_cpl.append(cpl)

                if move.expected_points_loss is not None:
                    all_epl.append(
                        float(move.expected_points_loss)
                    )

                phase = move.game_phase or "unknown"
                phase_stats = phase_data[phase]

                phase_stats["moves"] += 1

                if move.centipawn_loss is not None:
                    phase_stats["total_cpl"] += float(
                        move.centipawn_loss
                    )
                    phase_stats["cpl_count"] += 1

                counter_key = {
                    "blunder": "blunders",
                    "mistake": "mistakes",
                    "inaccuracy": "inaccuracies",
                }.get(classification)

                if counter_key:
                    phase_stats[counter_key] += 1

            # Determine the player's game result.
            if game.result == "1/2-1/2":
                draws += 1
            elif (
                game.result == "1-0"
                and player_color == "white"
            ) or (
                game.result == "0-1"
                and player_color == "black"
            ):
                wins += 1
            elif game.result in ("1-0", "0-1"):
                losses += 1

            opening_name = game.opening or "Unknown"
            opening_counts[opening_name] += 1

            recent_games.append({
                "game_id": str(game.id),
                "played_at": game.created_at,
                "opening": opening_name,
                "result": game.result,
                "player_color": player_color,
                "moves": len(player_moves),
                "average_cpl": (
                    round(sum(game_cpl) / len(game_cpl), 2)
                    if game_cpl else None
                ),
                "blunders": game_blunders,
            })

        def average(values):
            return (
                round(sum(values) / len(values), 3)
                if values else None
            )

        phase_summary = {}

        for phase, values in phase_data.items():
            phase_summary[phase] = {
                "moves": values["moves"],
                "average_cpl": (
                    round(
                        values["total_cpl"] / values["cpl_count"],
                        2,
                    )
                    if values["cpl_count"] else None
                ),
                "blunders": values["blunders"],
                "mistakes": values["mistakes"],
                "inaccuracies": values["inaccuracies"],
            }

        completed_games = wins + draws + losses

        return {
            "username": username,
            "platform": platform,
            "games_analyzed": len(recent_games),
            "total_moves": total_player_moves,
            "results": {
                "wins": wins,
                "draws": draws,
                "losses": losses,
                "win_rate": (
                    round(wins / completed_games * 100, 2)
                    if completed_games else None
                ),
            },
            "performance": {
                "average_cpl": average(all_cpl),
                "average_expected_points_loss": average(all_epl),
                "classification_counts": dict(
                    classification_counts
                ),
            },
            "phase_performance": phase_summary,
            "opening_frequency": [
                {"opening": name, "games": count}
                for name, count in opening_counts.most_common(10)
            ],
            "recent_games": list(reversed(recent_games[-10:])),
        }
