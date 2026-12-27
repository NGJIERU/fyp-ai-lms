# AI-Powered LMS

Final Year Project: a learning management system with an AI tutor, quizzes and material recommendations for students, lecturers and admins.

## Files
- `README.md`: public introduction and setup guide.
- `PROJECT_NOTES.txt`: longer developer guide.
- `.gitignore`: files kept out of git.

## Folders
- `backend`: FastAPI API, AI tutor and crawlers.
- `frontend`: Next.js web app.
- `docs`: design and operations documents.
- `scripts`: manual helper scripts.
- `.github/workflows`: manual Fly.io deployment.

Each source folder has its own `CLAUDE.md`.

## Tech stack
- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS 4
- **Backend:** Python 3.11, FastAPI, SQLAlchemy, Alembic
- **Database:** PostgreSQL (Supabase in production)
- **AI:** Qwen2.5-72B through Hugging Face; local `all-MiniLM-L6-v2` embeddings
- **Login:** own JWT and bcrypt, not Supabase Auth
- **Hosting:** Vercel (frontend), Fly.io (backend config)

## Run locally
Needs PostgreSQL running, `backend/.env` (from `.env.example`) and the dependencies installed as in `README.md`.

Backend, on port 8000:
```bash
cd backend && source venv/bin/activate && uvicorn app.main:app --reload --port 8000
```

Frontend, on port 3000. In `frontend/.env.local`, leave `NEXT_PUBLIC_API_BASE_URL` empty so `/api` is proxied to port 8000:
```bash
cd frontend && npm run dev
```

## Tests
```bash
cd backend && venv/bin/python -m pytest tests/test_public_access.py tests/test_tutor_service.py
```
- Name the test files you want. Some files in `backend/tests` are manual scripts and break a full `pytest` run; see `backend/tests/CLAUDE.md`.
- `test_check_answer_delegates_to_checker` is a known failure (outdated arguments).
- The frontend has no tests; use `npm run lint`.

## Take care
- Keep `ENABLE_CODE_EXECUTION` off on public servers: it runs submitted code without a sandbox.
- Never put real passwords or connection strings in tracked files.
