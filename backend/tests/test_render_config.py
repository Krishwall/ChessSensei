from app.chess.engine import _default_hash_mb, _default_threads, resolve_engine_path
from app.database import build_database_url
from app.main import _parse_cors_origin_regex, _parse_cors_origins


def test_build_database_url_normalizes_postgres_schemes(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgres://user:pass@db.render.com:5432/chess")
    url = build_database_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.host == "db.render.com"
    assert url.database == "chess"

    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@db.supabase.co:6543/postgres")
    url2 = build_database_url()
    assert url2.drivername == "postgresql+psycopg"
    assert url2.port == 6543


def test_build_database_url_falls_back_to_postgres_vars(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_USER", "localuser")
    monkeypatch.setenv("POSTGRES_PASSWORD", "secret")
    monkeypatch.setenv("POSTGRES_HOST", "localhost")
    monkeypatch.setenv("POSTGRES_PORT", "5432")
    monkeypatch.setenv("POSTGRES_DB", "chesssensei")

    url = build_database_url()
    assert url.drivername == "postgresql+psycopg"
    assert url.username == "localuser"
    assert url.database == "chesssensei"


def test_resolve_engine_path_uses_configured_env(monkeypatch, tmp_path):
    fake_bin = tmp_path / "stockfish"
    fake_bin.write_text("binary")
    monkeypatch.setenv("STOCKFISH_PATH", str(fake_bin))

    assert resolve_engine_path() == fake_bin


def test_render_stockfish_defaults(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("STOCKFISH_THREADS", raising=False)
    monkeypatch.delenv("STOCKFISH_HASH", raising=False)

    assert _default_threads() == 1
    assert _default_hash_mb() == 64


def test_parse_cors_origins(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://chesssensei.vercel.app/, http://localhost:5173")
    assert _parse_cors_origins() == [
        "https://chesssensei.vercel.app",
        "http://localhost:5173",
    ]

    monkeypatch.setenv("CORS_ORIGINS", "*")
    assert _parse_cors_origins() == ["*"]
    monkeypatch.delenv("CORS_ORIGIN_REGEX", raising=False)
    assert _parse_cors_origin_regex() is None

    monkeypatch.setenv("CORS_ORIGINS", "https://chesssensei.vercel.app")
    assert _parse_cors_origin_regex() == r"https://.*\.vercel\.app"
