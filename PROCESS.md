- First steps, decide on the approach for this project -> Agentic AI
- Reason: Not enough time to code this all myself.
- Next, direct AI to read all the correspondence and give a brief summary of goal, scope and requirements.
- Configure copilot-instructions.md to follow coding style I am familiar with and like.
- Make a quick overview .md file to track all deliverables. 
- Fetched look up tables and converted to CSV so agent can read and access them (`lookuptablefortheukauthoritycodesfor2024.csv` at repo root).
- Made the following decisions.
    - Drop the SKU conversion endpoint. 
    - Almost nobody used it so not worth having, will be documented in case anyone was actually using it.
    - Add a /health endpoint to check system health and that it is running
    - Provide peace of mind, previous program was temperamental.
- AI analysed the sample CSVs and the Q2 PDF report.
    - May and June match the PDF exactly. April has no CSV, so it can't be tested.
    - PDF shows one warehouse per county, but in reality a county can have many.
- Built the schema and seed (TDD, mocked DB tests; then verified against the real local DB).
    - `db/schema.sql` and `db/seed.sql` are idempotent; run with `python -m app.setup_db`.
    - Constraints checked for real: SKU format, quantity > 0, unique county code.
    - Unmapped regions (East Midlands, West Midlands, East of England, Wales, Scotland, Northern Ireland) have no warehouse; handled by the unassigned rule below. Products are created on first sale (see below).
    - Schema style: `id INT GENERATED ALWAYS AS IDENTITY` with a separate `PRIMARY KEY (id)`, and foreign keys declared as `FOREIGN KEY` lines at the bottom of each table rather than inline.
    - `schema.sql` must stay free of `DROP DATABASE`, `CREATE DATABASE` and `\c`: the Python runner can't execute them and they are unsafe to re-run. The database is created once with `createdb pangolin`.
- Built SKU conversion, postcode lookup, repository and `POST /log` (TDD, mocked; 75 tests, 99% coverage, pylint 10/10).
    - Verified end to end against the local DB and the live postcodes.io API: Surrey, Hull and Hampshire were created on first use and linked to their warehouses.
    - Decisions taken while continuing: unknown SKUs in the valid format are created on first sale (confirmed); `/log` accepts JSON or form data and an optional `date` (YYYY-MM-DD, not in the future) so paper backlog can be entered (confirmed); today is the default date.
    - Unmapped regions: the sale is still recorded, a warning is logged, and `/report` will show it as "unassigned". Considered silently ignoring or rejecting such sales, but they are real orders from valid postcodes; dropping them would under-count demand and hide where the warehouse mapping has gaps. Wales, for example, comes back from postcodes.io with a null region.
    - postcodes.io quirk handled: a null county comes back with the placeholder code `E99999999`, so the district is used instead.
- More decisions.
    - /log is POST only, as it records data rather than fetching it.
    - A bad postcode returns a 4xx and nothing is logged.
    - Many-to-many between counties and warehouses (`county_warehouse` link table).
    - Counties are not hardcoded; they are created from the postcodes.io response so real data works.
    - Region-to-warehouse mapping is seeded data, not code.
    - Warehouses seeded as `north_east`, `south_east`, `south_west`, `london`, `north_west`.
    - Stack is only Flask and psycopg2 (plus python-dotenv, requests, pytest). No Docker.
    - Using the local Postgres for now: database `pangolin`, user `hectorleonvalle`, config via `.env` (git-ignored; `.env.example` committed).
    - Map the region "Yorkshire and The Humber" to the `north_east` warehouse, so East Riding of Yorkshire matches the PDF. (An earlier note said to leave it unmapped; this replaces it.) Other regions follow the ONS-to-warehouse seed mapping.
- Built `GET /report` (TDD, mocked; 121 tests, 99% coverage, pylint 10/10).
    - Per tor.md the report does the forecasting: `?month=&year=`, `?quarter=&year=` or `?year=` summarises that period and forecasts the following period of the same type.
    - Response: totals (units, orders), per-warehouse units, share, previous units, trend and counties, an "unassigned" block, and a forecast allocation per warehouse.
    - Forecast method: projected units = current units adjusted by growth since the previous period (capped at +/-50%); allocation % = share of projected units. Trend is null when the previous period had no demand.
    - A county served by several warehouses has its units split equally between them.
    - Unassigned sales are shown in the report and excluded from the allocation.
    - Invalid period arguments (missing year, month and quarter together, out of range) return 400.

- Code structure rule: `app/api.py` contains only the API routes; every helper they use lives in `app/api_functions.py`. `app = Flask(__name__)` is a module-level global (no app factory). Run with `python run.py` from the repo root (or `flask --app app.api run`). Always keep `app.` package-style imports (e.g. `from app.db import ...`) and never run files inside `app/` directly, otherwise Python cannot find the `app` package.

- Acceptance check of `/report` against the sample CSVs and Q2 PDF (loaded with a throwaway script, then removed from the DB).
    - 56 of the 132 May/June rows had full postcodes unknown to postcodes.io (the sample data is partly synthetic). Strict rejection would have lost 42% of the sales.
    - Decision: if the full postcode is unknown but its outward code exists (e.g. GU5), use the county of the nearest real postcode to that outward code and log a warning; if the outward code does not exist, reject with a 400 as before. The old code silently defaulted to Hampshire, which we do not do.
    - Result: 124 of 132 rows loaded. The 8 rejected rows have non-existent outward codes (GU13, SO33, SO44, SO47, SO48, SO49): May 126 units vs the PDF 132 (6 units in rejected rows), June 111 vs 123 (12 units in rejected rows). The gaps are exactly the rejected rows.
    - Per-county figures differ from the PDF because it labels some areas differently (e.g. a single East Yorkshire line, where we report Hull and East Riding separately under `north_east`).
    - Fallback accuracy limit: for an unknown full postcode the county is that of a nearby postcode, which can be wrong near a county boundary.

- Added `GET /` returning a JSON welcome ("Welcome to Pangolin Protections API") and the list of endpoints, so hitting the server in a browser does not look broken.

- Added `GET /health` (200 when `SELECT 1` succeeds, 503 otherwise; the check lives in `api_functions.check_database`). Verified against the live DB and with an unreachable port.
- Replaced README.md (it only held the assessment brief) with a short run guide: venv, `.env`, `createdb pangolin`, `python -m app.setup_db`, `python run.py`, endpoints, forecast method, differences from the old server and tests. The brief remains in git history.

- Added a database-level rule that a sale date cannot be in the future: `CHECK (sale_date <= CURRENT_DATE)` on `sale`, matching the check already done in `/log`. `CREATE TABLE IF NOT EXISTS` does not change an existing table, so it was applied once to the local DB with `ALTER TABLE sale ADD CONSTRAINT sale_sale_date_check ...`; a fresh database gets it from `schema.sql`.

- Added a short README.md to each folder we created (`app/`, `app/services/`, `tests/`, `db/`) describing what each file does and how to run it.
