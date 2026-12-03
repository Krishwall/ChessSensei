import re
import chess.pgn
import httpx

from io import StringIO

BASE_URL = "https://api.chess.com/pub"

HEADERS = {
    "User-Agent": "ChessSensei/0.1 (game analysis application)"
}

class ChessComImportError(Exception):
    pass

def extract_game_id(game_url: str) -> str:
    pattern = r"chess\.com/game/(?:live|daily)/(\d+)"

    match = re.search(pattern, game_url)

    if not match:
        raise ChessComImportError(
            "Invalid or unsupported Chess.com game URL."
        )

    return match.group(1)

async def fetch_json(client: httpx.AsyncClient, url: str):
    response = await client.get(url)
    response.raise_for_status()
    return response.json()

async def fetch_game_pgn(
    username: str,
    game_id: str
) -> str:

    username = username.strip().lower()

    async with httpx.AsyncClient(
        headers=HEADERS,
        timeout=30
    ) as client:

        archives_url = (
            f"{BASE_URL}/player/{username}/games/archives"
        )

        try:
            archive_data = await fetch_json(
                client,
                archives_url
            )
        except httpx.HTTPError as exc:
            raise ChessComImportError(
                f"Could not retrieve player archives: {exc}"
            ) from exc

        archives = list(
            reversed(archive_data.get("archives", []))
        )

        for archive_url in archives:

            try:
                archive = await fetch_json(client, archive_url)
            except httpx.HTTPError:
                continue

            for game in archive.get("games", []):

                game_url = game.get("url", "")
                found_id = game_url.rstrip("/").split("/")[-1]

                if found_id == game_id:
                    pgn = game.get("pgn")

                    if not pgn:
                        raise ChessComImportError(
                            "The game does not contain a PGN."
                        )

                    return pgn

    raise ChessComImportError(
        "Game not found in this player's public archives."
    )

def parse_pgn(pgn_text: str, game_id: str):

    game = chess.pgn.read_game(StringIO(pgn_text))

    if game is None:
        raise ChessComImportError("Could not parse the PGN.")

    if game.errors:
        raise ChessComImportError(
            f"PGN contains invalid moves: {game.errors}"
        )

    if game.headers.get("Variant", "Standard") != "Standard":
        raise ChessComImportError(
            "Only standard chess is supported in this version."
        )

    moves = []
    board = game.board()

    for ply, move in enumerate(game.mainline_moves(), start=1):

        san = board.san(move)

        moves.append({
            "ply": ply,
            "move_number": board.fullmove_number,
            "color": "white" if board.turn else "black",
            "san": san,
            "uci": move.uci()
        })

        board.push(move)

    return {
        "game_id": game_id,
        "source": "chess.com",
        "white": game.headers.get("White"),
        "black": game.headers.get("Black"),
        "result": game.headers.get("Result", "*"),
        "date": game.headers.get("Date"),
        "time_control": game.headers.get("TimeControl"),
        "opening": game.headers.get("ECO"),
        "moves": moves
    }

async def import_chesscom_game(
    game_url: str,
    username: str
):
    game_id = extract_game_id(game_url)

    pgn = await fetch_game_pgn(
        username=username,
        game_id=game_id
    )

    return parse_pgn(pgn, game_id)