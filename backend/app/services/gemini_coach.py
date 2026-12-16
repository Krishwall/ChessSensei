import asyncio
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
        return os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL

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

        if classification == "brilliant":
            task_line = (
                f"In 1 short sentence (max 25 words), praise {played_label} as a brilliant major-piece sacrifice and state the winning tactical idea."
            )
        elif classification == "great":
            task_line = (
                f"In 1 short sentence (max 25 words), praise {played_label} as the only winning move on the board and explain why."
            )
        elif classification in ("best", "excellent") and played_move == best_move:
            task_line = (
                f"In 1 short sentence (max 22 words), explain why {played_label} is the strongest move here."
            )
        elif classification in ("best", "excellent", "good"):
            task_line = (
                f"In 1-2 short sentences (max 32 words), note why {played_label} works and briefly what {best_label} offered instead."
            )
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
            base = f"{played_label} is a {classification} costing {round(float(cpl))} cp."
        else:
            base = f"{played_label} is a {classification} that weakens your position."

        if best_label and best != played:
            return f"{base} {best_label} was stronger here."
        return base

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
            response = await http_client.post(url, json=payload, headers=headers)
            if response.status_code == 400 and "thinkingConfig" in generation_config:
                generation_config.pop("thinkingConfig", None)
                response = await http_client.post(url, json=payload, headers=headers)

            response.raise_for_status()
            data = response.json()

            candidates = data.get("candidates") or []
            text_parts: list[str] = []
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                for part in parts:
                    if isinstance(part, dict) and part.get("text"):
                        text_parts.append(part["text"].strip())

            feedback = " ".join(text_parts).strip()
            if not feedback:
                feedback = cls.build_fallback_feedback(move)
                return {
                    "feedback": feedback,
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
    async def explain_moves_batch(
        cls,
        moves: list[dict[str, Any]],
        concurrency: int = 5,
    ) -> list[dict[str, Any]]:
        if not moves:
            return []

        if not cls.is_configured():
            return [
                {
                    "ply": m.get("ply"),
                    "feedback": cls.build_fallback_feedback(m),
                    "source": "engine_fallback",
                    "ai_configured": False,
                }
                for m in moves
            ]

        semaphore = asyncio.Semaphore(concurrency)
        async with httpx.AsyncClient(timeout=25.0) as client:
            async def _run_one(move: dict[str, Any]) -> dict[str, Any]:
                async with semaphore:
                    result = await cls.explain_move(move, client=client)
                    return {"ply": move.get("ply"), **result}

            return await asyncio.gather(*(_run_one(m) for m in moves))
