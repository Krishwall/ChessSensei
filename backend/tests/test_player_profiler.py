
from app.chess.player_profiler import PlayerProfiler


def test_player_profile_across_multiple_games():
    games = [
        {
            "headers": {
                "White": "Krish",
                "Black": "Opponent1",
            },
            "move_analyses": [
                {
                    "color": "white",
                    "game_phase": "middlegame",
                    "classification": "blunder",
                    "centipawn_loss": 200,
                    "expected_points_loss": 0.4,
                },
                {
                    "color": "black",
                    "game_phase": "middlegame",
                    "classification": "best",
                    "centipawn_loss": 0,
                    "expected_points_loss": 0,
                },
            ],
        },
        {
            "headers": {
                "White": "Opponent2",
                "Black": "Krish",
            },
            "move_analyses": [
                {
                    "color": "white",
                    "game_phase": "opening",
                    "classification": "good",
                    "centipawn_loss": 15,
                    "expected_points_loss": 0.02,
                },
                {
                    "color": "black",
                    "game_phase": "middlegame",
                    "classification": "mistake",
                    "centipawn_loss": 90,
                    "expected_points_loss": 0.2,
                },
            ],
        },
    ]

    profiler = PlayerProfiler("Krish")
    profile = profiler.build_profile(games)

    assert profile["games_analyzed"] == 2
    assert profile["total_moves"] == 2

    assert profile["classification_counts"]["blunder"] == 1
    assert profile["classification_counts"]["mistake"] == 1

    assert profile["average_centipawn_loss"] == 145
    assert profile["average_expected_points_loss"] == 0.3


def test_unknown_player_is_ignored():
    profiler = PlayerProfiler("Krish")

    games = [
        {
            "headers": {
                "White": "Player1",
                "Black": "Player2",
            },
            "move_analyses": [],
        }
    ]

    profile = profiler.build_profile(games)

    assert profile["games_analyzed"] == 0
    assert profile["total_moves"] == 0


def test_case_insensitive_player_matching():
    profiler = PlayerProfiler("KRISH")

    game = {
        "headers": {
            "White": "Krish",
            "Black": "Opponent",
        },
        "move_analyses": [
            {
                "color": "white",
                "game_phase": "opening",
                "classification": "best",
                "centipawn_loss": 0,
                "expected_points_loss": 0,
            }
        ],
    }

    profile = profiler.build_profile([game])

    assert profile["games_analyzed"] == 1
    assert profile["total_moves"] == 1
