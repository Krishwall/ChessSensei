class CoachingInsightsService:
    MIN_GAMES_FOR_TRENDS = 3
    MIN_PHASE_MOVES = 8

    @staticmethod
    def generate_insights(analytics: dict) -> dict:
        insights = []

        games = analytics.get("games_analyzed", 0)
        total_moves = analytics.get("total_moves", 0)

        performance = analytics.get("performance", {})
        classifications = performance.get("classification_counts", {})

        average_cpl = performance.get("average_cpl")

        # 1. Check whether enough games exist for reliable trends.
        if games < CoachingInsightsService.MIN_GAMES_FOR_TRENDS:
            insights.append(
                {
                    "category": "data_quality",
                    "severity": "info",
                    "title": "More games needed",
                    "observation": (
                        f"You have analyzed {games} game(s). "
                        "At least 3 games are recommended before "
                        "drawing meaningful performance trends."
                    ),
                    "recommendation": (
                        "Import more games to build a reliable performance profile."
                    ),
                }
            )

        # 2. Analyze move classification distribution.
        blunders = classifications.get("blunder", 0)
        mistakes = classifications.get("mistake", 0)
        inaccuracies = classifications.get("inaccuracy", 0)

        total_errors = blunders + mistakes + inaccuracies

        if total_moves > 0:
            error_rate = total_errors / total_moves * 100
            blunder_rate = blunders / total_moves * 100

            if blunder_rate >= 5:
                insights.append(
                    {
                        "category": "tactical_accuracy",
                        "severity": "high",
                        "title": "Frequent blunders",
                        "observation": (
                            f"{blunders} of your {total_moves} moves "
                            f"were classified as blunders "
                            f"({blunder_rate:.1f}%)."
                        ),
                        "recommendation": (
                            "Practise tactical puzzles and develop "
                            "a habit of checking your opponent's "
                            "threats before every move."
                        ),
                    }
                )

            if error_rate >= 25:
                insights.append(
                    {
                        "category": "move_quality",
                        "severity": "medium",
                        "title": "Move accuracy needs attention",
                        "observation": (
                            f"{error_rate:.1f}% of your analyzed moves "
                            "were inaccuracies, mistakes, or blunders."
                        ),
                        "recommendation": (
                            "After choosing a candidate move, "
                            "look for your opponent's strongest "
                            "possible response before playing it."
                        ),
                    }
                )

        # 3. Identify the weakest game phase.
        phase_performance = analytics.get("phase_performance", {})

        eligible_phases = [
            (phase, data)
            for phase, data in phase_performance.items()
            if phase != "unknown"
            and data.get("moves", 0) >= CoachingInsightsService.MIN_PHASE_MOVES
            and data.get("average_cpl") is not None
        ]

        if len(eligible_phases) >= 2 and average_cpl is not None:
            weakest_phase, weakest_data = max(
                eligible_phases,
                key=lambda item: item[1]["average_cpl"],
            )

            phase_cpl = weakest_data["average_cpl"]

            if phase_cpl > average_cpl * 1.25 and phase_cpl - average_cpl >= 8:
                insights.append(
                    {
                        "category": "game_phase",
                        "severity": "medium",
                        "title": f"{weakest_phase.title()} is your weakest phase",
                        "observation": (
                            f"Your average CPL in the "
                            f"{weakest_phase} is {phase_cpl}, "
                            f"compared with your overall average "
                            f"of {average_cpl}."
                        ),
                        "recommendation": (
                            f"Spend more training time studying "
                            f"{weakest_phase} positions from your "
                            "own games."
                        ),
                    }
                )

        # 4. Identify a positive performance signal.
        if (
            average_cpl is not None
            and average_cpl <= 15
            and games >= CoachingInsightsService.MIN_GAMES_FOR_TRENDS
        ):
            insights.append(
                {
                    "category": "strength",
                    "severity": "positive",
                    "title": "Consistent move accuracy",
                    "observation": (
                        f"Your average centipawn loss is "
                        f"{average_cpl}, indicating relatively "
                        "accurate play in your analyzed games."
                    ),
                    "recommendation": (
                        "Maintain this consistency while focusing "
                        "on converting advantageous positions."
                    ),
                }
            )

        if not insights:
            insights.append(
                {
                    "category": "general",
                    "severity": "info",
                    "title": "No major pattern detected",
                    "observation": (
                        "The current performance metrics do not "
                        "show a strong recurring weakness."
                    ),
                    "recommendation": (
                        "Continue importing games to build a "
                        "more detailed performance history."
                    ),
                }
            )

        return {
            "games_analyzed": games,
            "insights_count": len(insights),
            "insights": insights,
        }
