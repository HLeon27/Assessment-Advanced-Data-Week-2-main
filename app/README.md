# app

The application package. Run everything from the repo root, never from inside this folder.

| File | Purpose |
| --- | --- |
| `api.py` | Flask routes only: `/`, `/health`, `/log`, `/report` |
| `api_functions.py` | Helpers used by the routes (input parsing, error responses, database check) |
| `repository.py` | All SQL: recording sales and the report queries |
| `config.py` | Reads database settings from environment variables / `.env` |
| `db.py` | Opens a PostgreSQL connection |
| `setup_db.py` | Creates the tables and seed data from `db/` |
| `services/` | Business logic, see [services/README.md](./services/README.md) |

## Run

```bash
python run.py                # start the API (from the repo root)
python -m app.setup_db       # create tables and seed data
```

Imports use the package form, e.g. `from app.db import get_connection`. Running a file in this folder directly gives `No module named 'app'`.
