# backend/app/core

Settings, database connection and security shared by the whole backend.

- `config.py`: All settings, read from environment variables. `ENABLE_CODE_EXECUTION` must stay off on public servers.
- `database.py`: SQLAlchemy engine, model base class and per-request session.
- `security.py`: Password hashing (bcrypt) and login token (JWT) creation.
