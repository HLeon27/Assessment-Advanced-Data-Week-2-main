# Pangolin Protections API

Flask + PostgreSQL service that records sales (`/log`) and reports on them with a next-period forecast (`/report`). Replaces the lost Node/SQLite server.

## Requirements

Python 3.10+ and a local PostgreSQL server (`createdb` and `psql` on your PATH).

## Setup

Run everything from the repo root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

cp .env.example .env        # then set DB_USER (and DB_PASSWORD if needed)
createdb pangolin
python -m app.setup_db      # creates tables and seed data; safe to re-run
```

Settings come from environment variables (`.env` is git-ignored): `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.

## Run

```bash
python run.py               # http://127.0.0.1:5000
```

Always use `python run.py` or `python -m app.<module>` from the repo root. Running files inside `app/` directly causes `No module named 'app'`.

## Endpoints

| Endpoint | Description |
| --- | --- |
| `GET /` | Welcome message and endpoint list |
| `GET /health` | `200` if the database is reachable, otherwise `503` |
| `POST /log` | Record a sale: `postcode`, `sku`, `quantity`, optional `date` (`YYYY-MM-DD`, not in the future). JSON or form data |
| `GET /report` | `?month=&year=`, `?quarter=&year=` or `?year=` |

```bash
curl -X POST localhost:5000/log -H 'Content-Type: application/json' \
  -d '{"postcode": "GU1 1AA", "sku": "42816593", "quantity": 2}'
curl "localhost:5000/report?quarter=2&year=2026"
```

**`/log`** converts old 8-digit SKUs to the modern `C########000` format, looks the county up on postcodes.io and stores the sale. Unknown SKUs are created on first sale. Errors: `400` bad input or unknown postcode, `503` lookup outage, `500` database failure.

**Postcodes.** If the full postcode is unknown but its outward code exists (e.g. `GU5`), the county of the nearest real postcode is used and a warning is logged. If the outward code does not exist, the sale is rejected.

**`/report`** summarises the period (units and orders in total, per warehouse and per county) and forecasts the next period of the same type:
- Projected units = current units adjusted by the growth since the previous period, capped at ±50%. Allocation % = each warehouse's share of projected units. The trend is `null` when the previous period had no sales.
- A county served by several warehouses has its units split equally between them.
- Sales from regions with no warehouse mapping are still recorded and shown as `unassigned`, but excluded from the allocation.

## Differences from the old server

- `/modernise` was removed: SKU conversion now happens automatically in `/log`.
- `/log` is POST only, a bad postcode is rejected instead of defaulting to Hampshire, and all SQL is parameterised.

## Tests

```bash
python -m pytest --cov=app
python -m pylint app tests run.py
```

Tests mock the database and the postcodes.io API; they never touch real data.

More detail on decisions is in [PROCESS.md](./PROCESS.md).
