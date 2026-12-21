import asyncio
import json
import logging
import os
from typing import Any

import chess
import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_BATCH_CHUNK_SIZE = 40


def _uci_pv_to_san(fen: str, pv_uci: list[str] | None, max_plies: int = 5) -> str:
    if not fen or not pv_uci:
        return "N/A"
    try:
        board = chess.Board(fen)
        san_moves: list[str] = []
        for uci in pv_uci[:max_plies]:
            move = chess.Move.from_uci(uci)
            if move not in board.legal_moves:
                break
            san_moves.append(board.san(move))
            board.push(move)
        return " ".join(san_moves) if san_moves else "N/A"
    except (ValueError, chess.IllegalMoveError, chess.InvalidMoveError):
        return " ".join(pv_uci[:max_plies])


def _format_move_label(move_number: int, color: str, san: str) -> str:
    dots = "." if color == "white" else "..."
    return f"{move_number}{dots} {san}"


def _extract_text_from_response(data: dict[str, Any]) -> str:
    candidates = data.get("candidates") or []
    text_parts: list[str] = []
    if candidates:
        parts = candidates[0].get("content", {}).get("parts", [])
        for part in parts:
            if isinstance(part, dict) and part.get("text"):
                text_parts.append(part["text"].strip())
    return " ".join(text_parts).strip()


def _parse_batch_json(raw_text: str) -> dict[int, str]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()

    parsed = json.loads(cleaned)
    items = parsed if isinstance(parsed, list) else parsed.get("moves", [])
    result: dict[int, str] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        ply = item.get("ply")
        feedback = item.get("feedback")
        if isinstance(ply, int) and isinstance(feedback, str) and feedback.strip():
            result[ply] = feedback.strip()
    return result


class GeminiCoachService:
    """Generates short, move-level coaching notes using the Gemini API."""

    @staticmethod
    def get_api_key() -> str | None:
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if key and key.strip():
            return key.strip()
        return None

    @staticmethod
    def get_model() -> str:
        return (
            os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
            or DEFAULT_GEMINI_MODEL
        )

    @classmethod
    def is_configured(cls) -> bool:
        return cls.get_api_key() is not None

    @staticmethod
    def build_prompt(move: dict[str, Any]) -> tuple[str, str]:
        move_number = move.get("move_number", 1)
        color = move.get("color", "white")
        played_move = move.get("played_move", "")
        best_move = move.get("best_move") or played_move
        classification = (move.get("classification") or "good").lower()
        cpl = move.get("centipawn_loss")
        mate = move.get("mate")
        mate_loss = move.get("mate_distance_loss")
        special = move.get("special")
        phase = move.get("game_phase") or "middlegame"
        evaluation = move.get("evaluation")
        fen_before = move.get("fen_before", "")
        fen_after = move.get("fen_after", "")
        pv_san = _uci_pv_to_san(fen_before, move.get("principal_variation"))

        played_label = _format_move_label(move_number, color, played_move)
        best_label = _format_move_label(move_number, color, best_move)

        if mate is not None:
            eval_str = f"Mate in {mate}"
        elif evaluation is not None:
            eval_str = f"{evaluation:+.2f} (from White's perspective)"
        else:
            eval_str = "Balanced"

        loss_parts = []
        if cpl is not None:
            loss_parts.append(f"{round(float(cpl))} centipawns lost")
        if mate_loss is not None:
            loss_parts.append(f"mate distance loss: {mate_loss}")
        if special:
            loss_parts.append(f"note: {special.replace('_', ' ')}")
        loss_str = ", ".join(loss_parts) if loss_parts else "minimal loss"

        system_instruction = (
            "You are ChessSensei, a crisp chess coach. "
            "Keep every response super short: at most 2 concise sentences and under 40 words total. "
            "No markdown headers, no bullet points, no fluff. Reference concrete pieces, squares, or threats."
        )

        if classification == "book":
            task_line = f"In 1 short sentence (max 22 words), explain the standard opening idea behind the book move {played_label}."
        elif classification == "brilliant":
            task_line = f"In 1 short sentence (max 25 words), praise {played_label} as a brilliant major-piece sacrifice and state the winning tactical idea."
        elif classification == "great":
            task_line = f"In 1 short sentence (max 25 words), praise {played_label} as the only winning move on the board and explain why."
        elif classification in ("best", "excellent") and played_move == best_move:
            task_line = f"In 1 short sentence (max 22 words), explain why {played_label} is the strongest move here."
        elif classification in ("best", "excellent", "good"):
            task_line = f"In 1-2 short sentences (max 32 words), note why {played_label} works and briefly what {best_label} offered instead."
        else:
            task_line = (
                f"In at most 2 short sentences (max 40 words total): "
                f"first state what went wrong with {played_label}, then state what {best_label} achieves instead."
            )

        user_prompt = (
            f"Move played: {played_label} ({color})\n"
            f"Best move: {best_label}\n"
            f"Classification: {classification} ({loss_str})\n"
            f"Game phase: {phase}\n"
            f"Eval before move: {eval_str}\n"
            f"Engine best line: {pv_san}\n"
            f"FEN before: {fen_before}\n"
            f"FEN after: {fen_after}\n\n"
            f"{task_line}"
        )

        return system_instruction, user_prompt

    @staticmethod
    def build_batch_prompt(moves: list[dict[str, Any]]) -> tuple[str, str]:
        system_instruction = (
            "You are ChessSensei, a crisp chess coach. "
            "For each chess move in the JSON input, write a super short coaching note "
            "(1-2 sentences, max 35 words each, plain text, no markdown). "
            "For mistakes/blunders/inaccuracies, state what went wrong and what best_move achieves instead. "
            "For brilliant/great/best/excellent/good moves, briefly state why it works. "
            'Return ONLY a JSON array of objects: [{"ply": <int>, "feedback": "<string>"}].'
        )

        compact_moves = []
        for m in moves:
            cpl = m.get("centipawn_loss")
            pv_san = _uci_pv_to_san(m.get("fen_before", ""), m.get("principal_variation"), max_plies=4)
            compact_moves.append(
                {
                    "ply": m.get("ply"),
                    "move": _format_move_label(
                        m.get("move_number", 1),
                        m.get("color", "white"),
                        m.get("played_move", ""),
                    ),
                    "best_move": (
                        _format_move_label(
                            m.get("move_number", 1),
                            m.get("color", "white"),
                            m["best_move"],
                        )
                        if m.get("best_move")
                        else None
                    ),
                    "classification": (m.get("classification") or "good").lower(),
                    "cpl": round(float(cpl)) if cpl is not None else None,
                    "phase": m.get("game_phase") or "middlegame",
                    "special": m.get("special"),
                    "best_line": pv_san,
                    "fen_before": m.get("fen_before", ""),
                }
            )

        user_prompt = json.dumps(compact_moves, separators=(",", ":"))
        return system_instruction, user_prompt

    @staticmethod
    def build_fallback_feedback(move: dict[str, Any]) -> str:
        move_number = move.get("move_number", 1)
        color = move.get("color", "white")
        played = move.get("played_move", "")
        best = move.get("best_move")
        classification = (move.get("classification") or "good").lower()
        cpl = move.get("centipawn_loss")
        special = move.get("special")

        played_label = _format_move_label(move_number, color, played)
        best_label = _format_move_label(move_number, color, best) if best else None

        if classification == "book":
            return f"{played_label} is an established theory book move developing smoothly in the opening."
        if classification == "brilliant":
            return f"{played_label} (!!) is a brilliant major-piece sacrifice that creates a decisive winning attack."
        if classification == "great":
            return f"{played_label} (!) is a great find—the only move that preserves your decisive edge."
        if classification == "best":
            return f"{played_label} matches the top engine choice and keeps your pieces well coordinated."
        if classification == "excellent":
            return f"{played_label} is virtually as strong as the top choice and maintains the initiative."
        if classification == "good":
            if best_label and best != played:
                return f"{played_label} is playable, though {best_label} keeps slightly sharper pressure."
            return f"{played_label} is a solid, reliable continuation in this position."

        reason_map = {
            "allowed_forced_mate": "allows a forced checkmate",
            "missed_forced_mate": "misses an immediate checkmate",
            "lost_forced_mate": "gives up a forced winning attack",
        }
        special_text = reason_map.get(special or "", "")

        if special_text:
            base = f"{played_label} {special_text}."
        elif cpl is not None:
            base = (
                f"{played_label} is a {classification} costing {round(float(cpl))} cp."
            )
        else:
            base = f"{played_label} is a {classification} that weakens your position."

        if best_label and best != played:
            return f"{base} {best_label} was stronger here."
        return base

    @classmethod
    async def _post_with_retry(
        cls,
        http_client: httpx.AsyncClient,
        url: str,
        payload: dict[str, Any],
        headers: dict[str, str],
        max_retries: int = 2,
    ) -> httpx.Response:
        gen_config = payload.get("generationConfig", {})

        for attempt in range(max_retries + 1):
            response = await http_client.post(url, json=payload, headers=headers)
            if response.status_code == 400 and "thinkingConfig" in gen_config:
                gen_config.pop("thinkingConfig", None)
                response = await http_client.post(url, json=payload, headers=headers)

            if response.status_code in (429, 503) and attempt < max_retries:
                retry_after = response.headers.get("Retry-After")
                try:
                    delay = min(8.0, float(retry_after)) if retry_after else 1.5 * (attempt + 1)
                except ValueError:
                    delay = 1.5 * (attempt + 1)
                await asyncio.sleep(delay)
                continue

            return response

        return response

    @classmethod
    async def explain_move(
        cls,
        move: dict[str, Any],
        client: httpx.AsyncClient | None = None,
    ) -> dict[str, Any]:
        api_key = cls.get_api_key()
        if not api_key:
            return {
                "feedback": cls.build_fallback_feedback(move),
                "source": "engine_fallback",
                "ai_configured": False,
            }

        model = cls.get_model()
        system_instruction, user_prompt = cls.build_prompt(move)

        generation_config: dict[str, Any] = {
            "temperature": 0.3,
            "maxOutputTokens": 120,
        }
        if "2.5" in model:
            generation_config["thinkingConfig"] = {"thinkingBudget": 0}

        payload = {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": generation_config,
        }

        url = f"{GEMINI_API_BASE}/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        }

        owns_client = client is None
        http_client = client or httpx.AsyncClient(timeout=20.0)

        try:
            response = await cls._post_with_retry(http_client, url, payload, headers)
            response.raise_for_status()
            feedback = _extract_text_from_response(response.json())
            if not feedback:
                return {
                    "feedback": cls.build_fallback_feedback(move),
                    "source": "engine_fallback",
                    "ai_configured": True,
                }

            return {
                "feedback": feedback,
                "source": "gemini",
                "ai_configured": True,
            }
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            logger.warning("Gemini move coaching failed: %s", exc)
            return {
                "feedback": cls.build_fallback_feedback(move),
                "source": "engine_fallback",
                "ai_configured": True,
            }
        finally:
            if owns_client:
                await http_client.aclose()

    @classmethod
    async def _explain_moves_chunk(
        cls,
        chunk: list[dict[str, Any]],
        client: httpx.AsyncClient,
    ) -> list[dict[str, Any]]:
        api_key = cls.get_api_key()
        model = cls.get_model()
        system_instruction, user_prompt = cls.build_batch_prompt(chunk)

        generation_config: dict[str, Any] = {
            "temperature": 0.3,
            "maxOutputTokens": min(8192, max(600, len(chunk) * 85)),
            "responseMimeType": "application/json",
        }
        if "2.5" in model:
            generation_config["thinkingConfig"] = {"thinkingBudget": 0}

        payload = {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": generation_config,
        }

        url = f"{GEMINI_API_BASE}/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key or "",
        }

        by_ply: dict[int, str] = {}
        try:
            response = await cls._post_with_retry(client, url, payload, headers)
            response.raise_for_status()
            raw_text = _extract_text_from_response(response.json())
            if raw_text:
                by_ply = _parse_batch_json(raw_text)
        except (httpx.HTTPError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("Gemini batch coaching chunk failed: %s", exc)

        results: list[dict[str, Any]] = []
        for move in chunk:
            ply = move.get("ply")
            feedback = by_ply.get(ply) if isinstance(ply, int) else None
            if feedback:
                results.append(
                    {
                        "ply": ply,
                        "feedback": feedback,
                        "source": "gemini",
                        "ai_configured": True,
                    }
                )
            else:
                results.append(
                    {
                        "ply": ply,
                        "feedback": cls.build_fallback_feedback(move),
                        "source": "engine_fallback",
                        "ai_configured": True,
                    }
                )
        return results

    @classmethod
    def partition_batch_moves(
        cls,
        moves: list[dict[str, Any]],
    ) -> tuple[dict[int, dict[str, Any]], list[tuple[int, dict[str, Any]]]]:
        results_by_index: dict[int, dict[str, Any]] = {}
        ai_targets: list[tuple[int, dict[str, Any]]] = []
        configured = cls.is_configured()

        for idx, move in enumerate(moves):
            cls_name = (move.get("classification") or "").lower()
            if cls_name == "book":
                results_by_index[idx] = {
                    "ply": move.get("ply"),
                    "feedback": cls.build_fallback_feedback(move),
                    "source": "book_theory",
                    "ai_configured": configured,
                }
            else:
                ai_targets.append((idx, move))

        return results_by_index, ai_targets

    @classmethod
    async def explain_moves_batch(
        cls,
        moves: list[dict[str, Any]],
        concurrency: int = 2,
        chunk_size: int = DEFAULT_BATCH_CHUNK_SIZE,
    ) -> list[dict[str, Any]]:
        if not moves:
            return []

        results_by_index, ai_targets = cls.partition_batch_moves(moves)

        if not ai_targets:
            return [results_by_index[i] for i in range(len(moves))]

        if not cls.is_configured():
            for idx, move in ai_targets:
                results_by_index[idx] = {
                    "ply": move.get("ply"),
                    "feedback": cls.build_fallback_feedback(move),
                    "source": "engine_fallback",
                    "ai_configured": False,
                }
            return [results_by_index[i] for i in range(len(moves))]

        chunks = [
            ai_targets[i : i + chunk_size]
            for i in range(0, len(ai_targets), chunk_size)
        ]

        semaphore = asyncio.Semaphore(max(1, concurrency))
        async with httpx.AsyncClient(timeout=45.0) as client:

            async def _run_chunk(
                chunk_pairs: list[tuple[int, dict[str, Any]]],
            ) -> list[tuple[int, dict[str, Any]]]:
                async with semaphore:
                    chunk_moves = [m for _, m in chunk_pairs]
                    chunk_res = await cls._explain_moves_chunk(
                        chunk_moves, client=client
                    )
                    return [
                        (pair_idx, res)
                        for (pair_idx, _), res in zip(chunk_pairs, chunk_res, strict=True)
                    ]

            chunk_results = await asyncio.gather(*(_run_chunk(c) for c in chunks))

        for group in chunk_results:
            for idx, res in group:
                results_by_index[idx] = res

        return [results_by_index[i] for i in range(len(moves))]
