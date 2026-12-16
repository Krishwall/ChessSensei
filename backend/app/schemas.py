from pydantic import BaseModel, Field


class ChessComImportRequest(BaseModel):
    game_url: str
    username: str = Field(min_length=1)


class MoveData(BaseModel):
    ply: int
    move_number: int
    color: str
    san: str
    uci: str


class ImportedGame(BaseModel):
    game_id: str
    source: str
    white: str | None
    black: str | None
    result: str
    date: str | None
    time_control: str | None
    opening: str | None
    moves: list[MoveData]


class PositionAnalysisRequest(BaseModel):
    fen: str
    depth: int = Field(default=15, ge=1, le=30)


class GameAnalysisRequest(BaseModel):
    game_url: str
    username: str = Field(min_length=1)
    depth: int = Field(default=12, ge=1, le=30)
    include_ai_coaching: bool = True


class PgnGameAnalysisRequest(BaseModel):
    pgn: str = Field(min_length=5)
    depth: int = Field(default=12, ge=1, le=30)
    include_ai_coaching: bool = True
