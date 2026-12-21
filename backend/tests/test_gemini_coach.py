from unittest.mock import AsyncMock, MagicMock

from app.services.gemini_coach import DEFAULT_BATCH_CHUNK_SIZE, GeminiCoachService


def _run_coro(coro):
    """Step an async coroutine without creating a Windows socketpair event loop."""
    try:
        while True:
            coro.send(None)
    except StopIteration as exc:
        return exc.value


def test_build_prompt_keeps_concise_constraints():
    move = {
        "move_number": 4,
        "color": "white",
        "played_move": "Ng5",
        "best_move": "Be2",
        "classification": "blunder",
        "centipawn_loss": 210,
        "game_phase": "opening",
        "evaluation": 0.4,
        "fen_before": "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
        "fen_after": "r1bqkb1r/pppp1ppp/2n2n2/4p1N1/2B1P3/8/PPPP1PPP/RNBQK2R b KQkq - 5 4",
        "principal_variation": ["d2d3", "f8e7"],
    }

    system_instruction, user_prompt = GeminiCoachService.build_prompt(move)

    assert "under 40 words" in system_instruction
    assert "4. Ng5" in user_prompt
    assert "4. Be2" in user_prompt
    assert "d3 Be7" in user_prompt
    assert "blunder" in user_prompt


def test_explain_move_without_api_key_returns_fallback(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    move = {
        "move_number": 12,
        "color": "black",
        "played_move": "Qh4",
        "best_move": "Be7",
        "classification": "mistake",
        "centipawn_loss": 135,
    }

    result = _run_coro(GeminiCoachService.explain_move(move))

    assert result["ai_configured"] is False
    assert result["source"] == "engine_fallback"
    assert "12... Qh4" in result["feedback"]
    assert "12... Be7" in result["feedback"]


def test_explain_move_with_gemini_api_response(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-123")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": (
                                "Qh4 leaves f7 undefended and walks into g3. "
                                "Developing with Be7 protects the king and prepares castling."
                            )
                        }
                    ]
                }
            }
        ]
    }

    mock_client = MagicMock()
    mock_client.post = AsyncMock(return_value=mock_response)

    move = {
        "move_number": 12,
        "color": "black",
        "played_move": "Qh4",
        "best_move": "Be7",
        "classification": "mistake",
        "centipawn_loss": 135,
    }

    result = _run_coro(GeminiCoachService.explain_move(move, client=mock_client))

    assert result["ai_configured"] is True
    assert result["source"] == "gemini"
    assert "Qh4" in result["feedback"]
    assert "Be7" in result["feedback"]
    mock_client.post.assert_awaited_once()


def test_explain_moves_batch_chunks_multiple_moves_into_one_call(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-123")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.headers = {}
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": (
                                '[{"ply": 1, "feedback": "1. e4 claims central space cleanly."},'
                                '{"ply": 2, "feedback": "1... c5 fights for d4 right away."}]'
                            )
                        }
                    ]
                }
            }
        ]
    }

    mock_client = MagicMock()
    mock_client.post = AsyncMock(return_value=mock_response)

    moves = [
        {
            "ply": 1,
            "move_number": 1,
            "color": "white",
            "played_move": "e4",
            "best_move": "e4",
            "classification": "best",
        },
        {
            "ply": 2,
            "move_number": 1,
            "color": "black",
            "played_move": "c5",
            "best_move": "c5",
            "classification": "best",
        },
    ]

    results = _run_coro(GeminiCoachService._explain_moves_chunk(moves, client=mock_client))

    assert len(results) == 2
    assert results[0]["source"] == "gemini"
    assert results[0]["feedback"] == "1. e4 claims central space cleanly."
    assert results[1]["source"] == "gemini"
    assert results[1]["feedback"] == "1... c5 fights for d4 right away."
    mock_client.post.assert_awaited_once()


def test_partition_batch_moves_skips_llm_for_book_moves(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-123")

    moves = [
        {
            "ply": 1,
            "move_number": 1,
            "color": "white",
            "played_move": "e4",
            "best_move": "e4",
            "classification": "book",
        },
        {
            "ply": 2,
            "move_number": 1,
            "color": "black",
            "played_move": "c5",
            "best_move": "c5",
            "classification": "book",
        },
        {
            "ply": 3,
            "move_number": 2,
            "color": "white",
            "played_move": "Qh5",
            "best_move": "Nf3",
            "classification": "inaccuracy",
        },
    ]

    results_by_index, ai_targets = GeminiCoachService.partition_batch_moves(moves)

    assert DEFAULT_BATCH_CHUNK_SIZE == 40
    assert sorted(results_by_index.keys()) == [0, 1]
    assert results_by_index[0]["source"] == "book_theory"
    assert results_by_index[1]["source"] == "book_theory"
    assert len(ai_targets) == 1
    assert ai_targets[0] == (2, moves[2])
