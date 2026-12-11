# Process

Decisions taken, in order, and why. Decisions only, no changelog, nothing left open.

## Approach
- Work agentically with AI: not enough time to code it all myself. The AI builds test-first and commits often; I review at checkpoints.
- Had the AI read all the correspondence and summarise goal, scope and requirements.
- `.github/copilot-instructions.md` holds my coding rules (Flask, psycopg2, python-dotenv, pytest, PEP 8, TDD, pylint 10/10).
- `NOTES.md` holds the project context.
- Converted the ONS lookup table to CSV so the AI could read it (`lookuptablefortheukauthoritycodesfor2024.csv`).

## Scope
- **Stack:** Flask, psycopg2, python-dotenv, requests, pytest. No Docker. Local PostgreSQL (`pangolin`), configured by `.env` (git-ignored, `.env.example` committed).
- **Dropped the SKU conversion endpoint:** almost nobody used it. Conversion now happens inside `/log`, and the removal is documented in the README.
- **Added `/health` and `/`:** the old system was temperamental, so there should be a quick check that it is running, and the root should not look broken.
- **`/log` is POST only:** it records data rather than fetching it. It accepts JSON or form data and an optional past `date`, so the paper backlog can be entered.
- **Bad input is rejected:** a bad postcode gives a 4xx and nothing is recorded. The old code silently defaulted to Hampshire.

## Data model
- Reviewed the sample CSVs and the Q2 PDF. The CSV totals for May and June match the PDF. April has no CSV.
- The PDF shows one warehouse per county, but a county can have several, so counties and warehouses are many-to-many (`county_warehouse`).
- Counties are not hardcoded. They are created from the postcodes.io response so real data works.
- The region-to-warehouse mapping is seeded data, not code.
- Warehouses are `north_east`, `south_east`, `south_west`, `london`, `north_west`. "Yorkshire and The Humber" maps to `north_east`.
- Unknown SKUs in the valid format are created on first sale.
- Schema style: `id INT GENERATED ALWAYS AS IDENTITY` with a separate `PRIMARY KEY`, and foreign keys as `FOREIGN KEY` lines at the bottom of each table.
- `schema.sql` and `seed.sql` stay idempotent and free of `DROP DATABASE`, `CREATE DATABASE` and `\c`, because the Python runner cannot execute them. The database is created once with `createdb pangolin`.
- `sale_date` cannot be in the future, enforced in `/log` and by a database check.

## Unmapped regions
- Regions with no warehouse (East Midlands, West Midlands, East of England, Wales, Scotland, Northern Ireland) are still recorded. A warning is logged and `/report` shows them as "unassigned".
- Ignoring them was considered and rejected: they are real orders from valid postcodes, so dropping them would under-count demand and hide gaps in the mapping.

## Postcodes
- If the full postcode is unknown but its outward code exists (e.g. `GU5`), the county of the nearest real postcode is used and a warning is logged. If the outward code does not exist, the sale is rejected.
- Reason: 56 of the 132 May and June sample rows had postcodes unknown to postcodes.io, and strict rejection would have lost 42% of the sales.
- Accepted limit: the fallback county can be wrong near a county boundary.
- Accepted limit: 8 rows with non-existent outward codes are rejected, so May shows 126 units against the PDF's 132, and June 111 against 123. The gaps are exactly the rejected rows.

## Reporting
- Per Tor's email, `/report` does the forecasting. `?month=&year=`, `?quarter=&year=` or `?year=` summarises that period and forecasts the next period of the same type.
- Forecast method: projected units = current units adjusted by growth since the previous period (capped at ±50%), and allocation % = each warehouse's share of projected units. This is deliberately simple and explainable. The PDF's forecast includes judgement calls that cannot be reproduced.
- A county served by several warehouses has its units split equally between them.
- Unassigned sales are shown but excluded from the allocation.
- Invalid periods return 400.
## Code structure
- `app/api.py` holds only the routes, and every helper it uses lives in `app/api_functions.py`. `app = Flask(__name__)` is a module-level global.
- Run with `python run.py` from the repo root. Keep `app.` package-style imports and never run files inside `app/` directly, otherwise Python cannot find the `app` package.
- Documentation: a short root README for running and using it, plus one in each folder we created.
