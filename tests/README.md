# tests

pytest suite. The database and the postcodes.io API are mocked, so the tests never touch real data or the network.

| File | Covers |
| --- | --- |
| `conftest.py` | Shared fixtures: the Flask test client and a mocked database connection |
| `test_api_*.py` | The routes: `/`, `/health`, `/log`, `/report` |
| `test_sku.py`, `test_postcode.py` | SKU conversion and postcode lookup |
| `test_periods.py`, `test_forecast.py`, `test_reports.py` | Report periods, forecast maths and report assembly |
| `test_repository.py` | SQL helpers (mock cursor) |
| `test_config.py`, `test_db.py`, `test_setup_db.py` | Settings, connection and the schema/seed runner |

## Run

From the repo root, with the venv active:

```bash
python -m pytest                      # all tests
python -m pytest --cov=app            # with coverage (must stay above 60%)
python -m pytest tests/test_sku.py    # one file
python -m pylint app tests run.py     # lint
```

New behaviour gets a failing test first. Put shared fixtures in `conftest.py` and mock all data access.
