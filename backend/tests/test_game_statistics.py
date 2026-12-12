
from app.chess.game_statistics import calculate_game_statistics


def test_game_statistics():
    moves = [
        {
            "color": "white",
            "game_phase": "opening",
            "classification": "best",
            "centipawn_loss": 0,
            "expected_points_loss": 0,
        },
        {
            "color": "black",
            "game_phase": "opening",
            "classification": "inaccuracy",
            "centipawn_loss": 40,
            "expected_points_loss": 0.1,
        },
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
            "classification": "good",
            "centipawn_loss": 15,
            "expected_points_loss": 0.02,
        },
    ]

    result = calculate_game_statistics(moves)

    assert result["white"]["total_moves"] == 2
    assert result["black"]["total_moves"] == 2

    assert result["white"]["blunders"] == 1
    assert result["black"]["inaccuracies"] == 1

    assert result["white"]["average_centipawn_loss"] == 100
    assert result["black"]["average_centipawn_loss"] == 27.5

    assert result["white"]["phase_statistics"]["middlegame"]["blunders"] == 1


def test_none_values_are_excluded_from_averages():
    moves = [
        {
            "color": "white",
            "game_phase": "endgame",
            "classification": "good",
            "centipawn_loss": None,
            "expected_points_loss": None,
        }
    ]

    result = calculate_game_statistics(moves)

    assert result["white"]["average_centipawn_loss"] is None
    assert result["white"]["average_expected_points_loss"] is None


def test_empty_game():
    result = calculate_game_statistics([])

    assert result["white"]["total_moves"] == 0
    assert result["black"]["total_moves"] == 0
    assert result["white"]["blunders"] == 0
