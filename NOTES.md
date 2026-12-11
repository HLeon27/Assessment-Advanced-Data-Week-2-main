# Project Notes

## Goal
Pangolin Protections (UK B2B roofing/insulation supplier) lost its retail sales server and database (wiped). Rebuild the system properly, not patched:

- Python, with clean maintainable code
- PostgreSQL, with schema constraints and setup/seed scripts
- Configuration and secrets via environment variables
- At least 60% test coverage
- Short, specific README (no chatty tone) for devs and users
- Runnable, with setup instructions

`source_code/index.js` (old JavaScript) is reference only. Don't copy its patterns.

## Stakeholders
- **Leona Whitby**, Director of Operations: sets requirements. Unsure the recovered code is the version that was running.
- **Marta Ledenbrau**, sales data entry: logs sales via `/log?postcode=&sku=&quantity=`. SKUs come from the PoS in the old format and are converted to the internal format.
- **Tor Andersen**, logistics: needs reports. Forecasting never worked and he edits by hand.
  - `/report?month=&year=`
  - `/report?quarter=&year=`
  - `/report?year=`

## Domain facts
- Old SKU to modern SKU: `'C' + sku + '000'` (8 chars becomes 12 chars).
- 5 warehouses, seeded in descriptive snake_case: `north_east`, `south_east`, `south_west`, `london`, `north_west`. The PDF shows each county under one warehouse, but in reality a county can be served by many warehouses, so the schema models many-to-many.
- Counties are NOT hardcoded or seeded. They are created on demand from the postcodes.io response when a valid postcode is logged (real data will contain many more counties than the samples).
- County identity is the ONS code returned by postcodes.io (`codes.admin_county`, falling back to `codes.admin_district` when `admin_county` is null, e.g. unitary authorities).
- Sample data: 5 distinct products, May-July 2026. May and June match the Q2 PDF exactly. April is missing, and the PDF also has a product (`C29481567000`) absent from the CSVs.

## Old code issues to avoid
- SQL injection in `/summary/range`.
- No error handling (`rows[0]`, `JSON.parse`, missing params).
- `/summary/year` and `/summary/month` ignore the year.
- Non-padded dates (`2026-7-4`).
- SKU logic differs between `/log` and `/modernise`.
- `/log` silently defaults to Hampshire when the lookup fails.
- GET used for writes.
- No `/report` endpoint exists in the old code (only `/summary/*`).
- Forecast endpoint is a stub.

## Rebuild plan
**Stack:** Flask, psycopg2, python-dotenv, requests, pytest (plus pytest-cov for the coverage requirement).

**Tables:**
- `warehouse(id, region)` (seeded: `north_east`, `south_east`, `south_west`, `london`, `north_west`)
- `county(id, name, la_code)` (upserted from the postcodes.io lookup)
- `county_warehouse(county_id, warehouse_id)` (many-to-many link, composite PK). Populated automatically when a county is first created, using the `region_warehouse` table below.
- `region_warehouse(region, warehouse_id)` (seeded, editable data mapping the postcodes.io `region` to warehouse(s); not hardcoded in code). Decision: "Yorkshire and The Humber" maps to `north_east` so East Riding of Yorkshire matches the PDF.
- `product(id, sku)`
- `sale(id, date, product_id, quantity, county_id)`

Add PK/FK, NOT NULL, UNIQUE (`sku`, `la_code`), `CHECK (quantity > 0)`, and an index on `sale.date`.

**Endpoints:**
- `POST /log` (POST only; body: postcode, sku, quantity). Returns a 4xx and records nothing if the postcode is invalid.
- `GET /report` (`?month=&year=`, `?quarter=&year=`, `?year=`). Summarises the period (units, orders, per warehouse and county, unassigned) and forecasts the next period of the same type with an allocation % per warehouse.
- `GET /health` (nice to have; checks DB connectivity).

**Decisions:**
- `/modernise` is dropped. SKU conversion stays as an internal function used by `/log`.
- Documentation must mention that `/modernise` was removed and why. Marta barely used it.
- Only Flask and psycopg2 for the app and DB layer (no ORM).

**Layout:**
```
app/{app,app_functions,config,db,setup_db}.py
app/services/{sku,postcode,reports}.py
db/{schema,seed}.sql
tests/  requirements.txt  .env.example  README.md
```

**Order of work:**
1. Inspect `sample-data/`.
2. Schema and seed scripts.
3. SKU and postcode services.
4. `/log`.
5. `/report`.
6. Tests and coverage.
7. README (venv-based setup; Docker deliberately out of scope; mention the removed `/modernise`).
