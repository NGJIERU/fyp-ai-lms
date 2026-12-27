# backend

FastAPI backend: API, AI tutor, crawlers, recommendations and database access.

- `Dockerfile`: Python 3.11 image with CPU-only PyTorch and the embedding model built in; serves on port 8000.
- `docker-compose.prod.yml`: Runs the backend on a shared server: 1 GB memory limit, no public port, code runner off.
- `.dockerignore`: Keeps secrets, the virtual environment and caches out of the image.
- `.env.example`: Template for `.env`, with every setting explained.
- `alembic.ini`: Alembic (database migration) settings.
- `fly.toml`: Fly.io app settings: region, machine size and health check.
- `pytest.ini`: Pytest settings; tests are collected from `tests/`.
- `requirements.txt`: Python dependencies.

Subfolders: `app` (source), `alembic` (migrations), `scripts` (command-line tools), `tests`, `media` and `uploads` (uploaded files).
