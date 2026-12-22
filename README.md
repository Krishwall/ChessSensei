<div align="center">

# ♟️ ChessSensei

**AI-Powered Chess Game Analyzer & Move-by-Move Coach**

*Stockfish engine precision paired with bite-sized Gemini coaching, Lichess opening theory detection, and an interactive 3D login studio.*

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React_19-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Three.js](https://img.shields.io/badge/Three.js-000000?style=for-the-badge&logo=threedotjs&logoColor=white)](https://threejs.org/)
[![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)](https://supabase.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)

</div>

---

## ✨ Features

- **Playful 3D Auth Studio** — Interactive Three.js chessboard on the Login & Signup pages where pieces hover-spin, bounce with quips, ripple tiles on click, and turn away when you type your password, backed by **Supabase Auth**.
- **Chess.com & PGN Import** — Import games directly from a Chess.com live/daily URL or paste any raw PGN, with configurable Stockfish search depth (`10`–`18`).
- **Move-by-Move Engine & Classification** — Stockfish MultiPV evaluation classifies every move:
  - `📖 Book` — Follows established opening theory from the Lichess openings catalog
  - `!! Brilliant` — Winning major-piece (`Q` / `R`) sacrifice
  - `! Great` — Only best move available on the board
  - `★ Best` / `✓ Excellent` / `• Good` — Accurate continuations
  - `?! Inaccuracy` / `? Mistake` / `?? Blunder` — Distinguishes piece-losing or game-losing blunders from non-fatal mistakes
- **Concise AI Move Coach (Ask Coach)** — Batched Gemini (`gemini-2.5-flash`) coaching explains in 1–2 crisp sentences what went wrong and what the engine's best move achieves instead. Book moves are handled locally, and generated notes are cached in PostgreSQL.
- **Live Lichess Openings & Variations** — Powered by the 5 Lichess `chess-openings` TSV files (`a.tsv`–`e.tsv`, filtered to lines > 4 plies) to display ECO codes, head openings, and variations live as you step through moves.
- **Interactive Analysis Board** — Vertical evaluation bar, clickable evaluation flow chart, last-move highlights, best-move arrow overlay, before/after move toggle, auto-play, keyboard shortcuts (`←`, `→`, `Home`, `End`, `f`), and an errors-only filter.
- **Player Analytics & Insights** — Tracks win rate, average centipawn loss (CPL), phase breakdowns (opening / middlegame / endgame), and actionable coaching insights across imported Chess.com games.

---

## 🧱 Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 19, TypeScript, Vite, React Router, Axios, Three.js, Lucide Icons, `chess.js` |
| **Backend** | FastAPI, Python 3.13, `python-chess`, Stockfish (UCI), `httpx`, SQLAlchemy 2, Alembic |
| **Database** | PostgreSQL (`psycopg` v3) |
| **Auth** | Supabase Auth (JWT verified via `supabase.auth.get_claims`) |
| **AI Coaching** | Google Gemini API (`gemini-2.5-flash` with batched JSON chunking + retry) |
| **Hosting** | Backend on **Render** (Docker) · Frontend on **Vercel** |

---

## 📁 Project Structure

```text
ChessSensei/
├── backend/
│   ├── app/
│   │   ├── chess/                  # Stockfish engine, analyzer, classifier, Lichess TSV opening detector
│   │   ├── models/                 # SQLAlchemy ORM models (User, Player, Game, MoveAnalysis)
│   │   ├── repositories/           # Database persistence queries
│   │   ├── services/               # Chess.com importer, GeminiCoachService, analytics & insights
│   │   ├── auth.py                 # Supabase JWT verification & user sync
│   │   ├── database.py             # PostgreSQL engine (DATABASE_URL or POSTGRES_* vars)
│   │   └── main.py                 # FastAPI app, lifespan, CORS, and REST endpoints
│   ├── migrations/                 # Alembic database migrations
│   ├── tests/                      # Pytest unit & integration tests
│   ├── Dockerfile                  # Render Docker build (installs Linux Stockfish + Python deps)
│   ├── start.sh                    # Runs Alembic migrations and starts Uvicorn
│   └── docker-compose.yml          # Local PostgreSQL 17 container
├── frontend/
│   ├── src/
│   │   ├── components/             # PlayfulChess3D, ChessBoard, EvaluationBar, EvalChart, Navbar, etc.
│   │   ├── context/                # Supabase AuthContext
│   │   ├── data/                   # Exported Lichess openings catalog JSON
│   │   ├── pages/                  # Login, Signup, Dashboard, GameDetails
│   │   ├── services/               # Axios client & API wrappers
│   │   └── utils/                  # Live ply-by-ply opening detector
│   └── vercel.json                 # SPA rewrite rules for Vercel
└── render.yaml                     # Render Blueprint for backend deployment
```

---

## 🚀 Local Development Setup

### Prerequisites

- **Python 3.12+** (project uses `.venv`)
- **Node.js 20+** and `npm`
- **Docker** (for local PostgreSQL) or a local PostgreSQL 17 instance
- A **Supabase** project (URL + Publishable/Anon key)
- *(Optional)* A **Gemini API Key** from Google AI Studio for live AI move explanations

### 1. Start PostgreSQL

```powershell
cd backend
docker compose up -d
```

### 2. Configure & Run Backend

Create `backend/.env` from [`backend/.env.example`](backend/.env.example):

```env
DATABASE_URL=postgresql+psycopg://chesssensei:user@localhost:5432/chesssensei
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-publishable-or-anon-key
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-2.5-flash
CORS_ORIGINS=http://localhost:5173
```

Install dependencies, run migrations, and start FastAPI:

```powershell
# From repository root
python -m venv .venv
.\.venv\Scripts\Activate.ps1

cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

> On Windows, Stockfish defaults to `backend/engines/stockfish/stockfish-windows-x86-64-universal.exe` (or set `STOCKFISH_PATH`).

### 3. Configure & Run Frontend

Create `frontend/.env` from [`frontend/.env.example`](frontend/.env.example):

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_SUPABASE_URL=https://your-project.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=your-supabase-publishable-or-anon-key
```

Start the Vite dev server:

```powershell
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173`**.

---

## 🧪 Testing & Linting

### Backend

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest tests --ignore=tests/test_game_persistence.py -v
..\.venv\Scripts\ruff.exe check app tests
```

*(Run the full suite including `tests/test_game_persistence.py` when your local PostgreSQL container is running.)*

### Frontend

```powershell
cd frontend
npm run build
npm run lint
```

---

## ☁️ Deployment

### Backend on Render (Docker)

1. Create a **Web Service** on Render connected to this repository with:
   - **Runtime**: `Docker`
   - **Root Directory**: `backend`
   - **Health Check Path**: `/health`
   *(Or use [`render.yaml`](render.yaml) as a Render Blueprint.)*
2. Set environment variables on Render:
   - `DATABASE_URL` (Render PostgreSQL Internal URL or Supabase Session Pooler URL)
   - `SUPABASE_URL` & `SUPABASE_KEY`
   - `GEMINI_API_KEY` & `GEMINI_MODEL=gemini-2.5-flash`
   - `CORS_ORIGINS` (your Vercel URL, e.g. `https://your-app.vercel.app`)

### Frontend on Vercel

1. Import the repository in **Vercel** and set **Root Directory** to `frontend`.
2. Add environment variables (`VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`).
3. [`frontend/vercel.json`](frontend/vercel.json) handles SPA routing on page reloads.
4. Add your Vercel domain to **Supabase → Authentication → URL Configuration** (**Site URL** and **Redirect URLs**).

---

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTION.md](CONTRIBUTION.md) before opening a pull request.
