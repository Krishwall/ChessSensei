from collections import Counter, defaultdict

CLASSIFICATIONS = [
    "book",
    "brilliant",
    "great",
    "best",
    "excellent",
    "good",
    "inaccuracy",
    "mistake",
    "blunder",
    "missed_win",
]


class PlayerProfiler:
    def __init__(self, player_name):
        self.player_name = player_name.strip().lower()

    def _get_player_color(self, headers):
        white = headers.get("White", "").strip().lower()
        black = headers.get("Black", "").strip().lower()

        if white == self.player_name:
            return "white"

        if black == self.player_name:
            return "black"

        return None

    def build_profile(self, games):
        classification_counts = Counter()
        phase_statistics = defaultdict(list)

        total_games = 0
        total_moves = 0
        centipawn_losses = []
        expected_points_losses = []

        special_events = Counter()

        for game in games:
            headers = game.get("headers", {})
            player_color = self._get_player_color(headers)

            if player_color is None:
                continue

            total_games += 1

            for move in game.get("move_analyses", []):
                if move.get("color") != player_color:
                    continue

                total_moves += 1

                classification = move.get("classification")

                if classification:
                    classification_counts[classification] += 1

                phase = move.get("game_phase", "unknown")
                phase_statistics[phase].append(move)

                cpl = move.get("centipawn_loss")

                if cpl is not None:
                    centipawn_losses.append(cpl)

                epl = move.get("expected_points_loss")

                if epl is not None:
                    expected_points_losses.append(epl)

                special = move.get("special")

                if special:
                    special_events[special] += 1

        phase_summary = {}

        for phase, moves in phase_statistics.items():
            valid_cpl = [
                move["centipawn_loss"]
                for move in moves
                if move.get("centipawn_loss") is not None
            ]

            phase_summary[phase] = {
                "total_moves": len(moves),
                "blunders": sum(
                    move.get("classification") == "blunder" for move in moves
                ),
                "mistakes": sum(
                    move.get("classification") == "mistake" for move in moves
                ),
                "inaccuracies": sum(
                    move.get("classification") == "inaccuracy" for move in moves
                ),
                "average_centipawn_loss": (
                    round(sum(valid_cpl) / len(valid_cpl), 2) if valid_cpl else None
                ),
            }

        profile = {
            "player": self.player_name,
            "games_analyzed": total_games,
            "total_moves": total_moves,
            "classification_counts": {
                classification: classification_counts.get(classification, 0)
                for classification in CLASSIFICATIONS
            },
            "average_centipawn_loss": (
                round(sum(centipawn_losses) / len(centipawn_losses), 2)
                if centipawn_losses
                else None
            ),
            "average_expected_points_loss": (
                round(
                    sum(expected_points_losses) / len(expected_points_losses),
                    4,
                )
                if expected_points_losses
                else None
            ),
            "phase_statistics": phase_summary,
            "special_events": dict(special_events),
        }

        profile["weaknesses"] = self._identify_weaknesses(profile)

        return profile

    def _identify_weaknesses(self, profile):
        weaknesses = []

        # Avoid drawing conclusions from very small samples.
        if profile["total_moves"] < 20:
            return weaknesses

        phases = profile["phase_statistics"]

        for phase, stats in phases.items():
            moves = stats["total_moves"]

            if moves < 10:
                continue

            blunder_rate = stats["blunders"] / moves
            mistake_rate = stats["mistakes"] / moves

            if blunder_rate >= 0.10:
                weaknesses.append(
                    {
                        "area": phase,
                        "issue": "frequent_blunders",
                        "severity": "high",
                        "evidence": {
                            "blunders": stats["blunders"],
                            "moves": moves,
                            "rate": round(blunder_rate, 3),
                        },
                    }
                )

            elif mistake_rate >= 0.15:
                weaknesses.append(
                    {
                        "area": phase,
                        "issue": "frequent_mistakes",
                        "severity": "medium",
                        "evidence": {
                            "mistakes": stats["mistakes"],
                            "moves": moves,
                            "rate": round(mistake_rate, 3),
                        },
                    }
                )

        return weaknesses
