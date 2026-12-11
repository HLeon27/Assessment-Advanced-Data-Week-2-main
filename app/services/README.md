# app/services

Business logic with no Flask code. Only `postcode.py` calls the network (postcodes.io); `reports.py` reads the database through `app/repository.py`.

| File | Purpose |
| --- | --- |
| `sku.py` | Converts an old 8-digit SKU to the modern `C########000` format |
| `postcode.py` | Looks up a postcode's county, ONS code and region. Falls back to the outward code (e.g. `GU5`) if the full postcode is unknown, otherwise rejects it |
| `periods.py` | Turns `?month=`, `?quarter=` or `?year=` into a period with start, end and previous/next periods |
| `forecast.py` | Trend-based allocation: projected units and each warehouse's share |
| `reports.py` | Builds the `/report` response from the database and the forecast |

## Try it

From the repo root, with the venv active:

```bash
python -c "from app.services.sku import to_modern_sku; print(to_modern_sku('42816593'))"
python -c "from app.services.postcode import lookup_postcode; print(lookup_postcode('GU1 1AA'))"
```

The postcode example calls the live postcodes.io API. Tests for these modules are in `tests/`.
