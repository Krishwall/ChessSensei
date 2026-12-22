# Contributing to ChessSensei

Thank you for your interest in contributing to **ChessSensei**! Whether you're fixing a bug, improving move classifications, refining the 3D scene, or adding tests, this guide will help you get started smoothly.

---

## 1. Getting Started

1. **Fork** the repository and clone your fork locally:
   ```bash
   git clone https://github.com/<your-username>/ChessSensei.git
   cd ChessSensei
   ```
2. **Create a feature branch** from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   ```
3. **Set up your local environment** following the steps in [README.md](README.md#-local-development-setup).
   - Never commit `.env` files, API keys, or Stockfish binaries. Use `.env.example` if you introduce new environment variables.

---

## 2. Project Conventions

### Backend (`backend/`)
- **Python & FastAPI**: Keep route handlers thin and place business logic in `app/services/` or `app/chess/`.
- **Database Changes**:
  - Update SQLAlchemy models in `app/models/`.
  - Generate and test an Alembic migration in `backend/migrations/versions/` (`alembic revision --autogenerate -m "..."`).
- **Linting & Tests**:
  ```powershell
  cd backend
  ..\.venv\Scripts\ruff.exe check app tests
  ..\.venv\Scripts\python.exe -m pytest tests --ignore=tests/test_game_persistence.py -v
  ```
  - When PostgreSQL is running locally, also run `pytest tests -v` to verify `test_game_persistence.py`.
  - Add unit tests in `backend/tests/` for any new classifier rule, opening parser logic, API endpoint, or coaching behavior (mock external HTTP calls to Gemini/Chess.com).

### Frontend (`frontend/`)
- **TypeScript & React**: Keep types in `frontend/src/types/` and API calls in `frontend/src/services/`.
- **Build & Lint**:
  ```powershell
  cd frontend
  npm run build
  npm run lint
  ```
  Both `tsc -b && vite build` and `eslint .` must pass with zero errors before opening a PR.

---

## 3. Opening Catalog Updates

- Opening data lives in `backend/app/chess/lichess_openings/{a,b,c,d,e}.tsv` and is exported to `frontend/src/data/openings_catalog.json`.
- Only include openings with **more than 4 plies** (`> 4` half-moves).
- If you update the TSV files, re-export `frontend/src/data/openings_catalog.json` and run `pytest tests/test_opening_detector.py -v`.

---

## 4. Commit & Pull Request Guidelines

Use clear, descriptive commit messages (Conventional Commits style preferred):
- `feat: ...` for new features
- `fix: ...` for bug fixes
- `refactor: ...` for code cleanup without behavior changes
- `test: ...` for adding or updating tests
- `docs: ...` for documentation updates

### Pull Request Checklist
- [ ] Code is scoped to the issue or feature and preserves existing behavior/comments.
- [ ] Backend `ruff check` and `pytest` pass.
- [ ] Frontend `npm run build` and `npm run lint` pass.
- [ ] Any new environment variables are documented in `.env.example` and `README.md`.
- [ ] Database schema changes include a tested Alembic migration.
