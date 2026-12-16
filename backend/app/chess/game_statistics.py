
from collections import Counter, defaultdict


CLASSIFICATIONS = [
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


def calculate_average(values):
    valid_values = [value for value in values if value is not None]

    if not valid_values:
        return None

    return round(sum(valid_values) / len(valid_values), 2)


def calculate_player_statistics(move_analyses, color):
    player_moves = [
        move
        for move in move_analyses
        if move["color"] == color
    ]

    classification_counts = Counter(
        move["classification"]
        for move in player_moves
    )

    phase_statistics = defaultdict(list)

    for move in player_moves:
        phase = move.get("game_phase", "unknown")
        phase_statistics[phase].append(move)

    phase_summary = {}

    for phase, moves in phase_statistics.items():
        phase_summary[phase] = {
            "total_moves": len(moves),
            "average_centipawn_loss": calculate_average(
                [move.get("centipawn_loss") for move in moves]
            ),
            "average_expected_points_loss": calculate_average(
                [move.get("expected_points_loss") for move in moves]
            ),
            "blunders": sum(
                move["classification"] == "blunder"
                for move in moves
            ),
            "mistakes": sum(
                move["classification"] == "mistake"
                for move in moves
            ),
            "inaccuracies": sum(
                move["classification"] == "inaccuracy"
                for move in moves
            ),
        }

    return {
        "color": color,
        "total_moves": len(player_moves),
        "classification_counts": {
            classification: classification_counts.get(classification, 0)
            for classification in CLASSIFICATIONS
        },
        "average_centipawn_loss": calculate_average(
            [move.get("centipawn_loss") for move in player_moves]
        ),
        "average_expected_points_loss": calculate_average(
            [move.get("expected_points_loss") for move in player_moves]
        ),
        "blunders": classification_counts.get("blunder", 0),
        "mistakes": classification_counts.get("mistake", 0),
        "inaccuracies": classification_counts.get("inaccuracy", 0),
        "phase_statistics": phase_summary,
    }


def calculate_game_statistics(move_analyses):
    return {
        "white": calculate_player_statistics(move_analyses, "white"),
        "black": calculate_player_statistics(move_analyses, "black"),
    }
