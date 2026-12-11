# db

PostgreSQL schema and reference data. Both scripts are safe to run repeatedly.

| File | Purpose |
| --- | --- |
| `schema.sql` | Tables, constraints and indexes: `warehouse`, `county`, `county_warehouse`, `region_warehouse`, `product`, `sale` |
| `seed.sql` | The 5 warehouses and the region-to-warehouse mapping |

## Run

Create the database once, then load both files from the repo root:

```bash
createdb pangolin
python -m app.setup_db
```

Do not add `DROP DATABASE`, `CREATE DATABASE` or `\c` to these files; the Python runner cannot execute them. Counties are not seeded: they are created from postcodes.io the first time a sale arrives. To change warehouse coverage, edit the region mapping in `seed.sql` and re-run. This only affects counties created afterwards.
