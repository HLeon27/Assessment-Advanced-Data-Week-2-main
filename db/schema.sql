-- Pangolin retail sales schema. Idempotent: safe to run repeatedly.

CREATE TABLE IF NOT EXISTS warehouse (
    id     SERIAL PRIMARY KEY,
    region TEXT NOT NULL UNIQUE
);

-- Populated on demand from the postcodes.io lookup, never hardcoded.
CREATE TABLE IF NOT EXISTS county (
    id      SERIAL PRIMARY KEY,
    name    TEXT NOT NULL,
    la_code TEXT NOT NULL UNIQUE
);

-- A county may be served by many warehouses and vice versa.
CREATE TABLE IF NOT EXISTS county_warehouse (
    county_id    INTEGER NOT NULL REFERENCES county (id) ON DELETE CASCADE,
    warehouse_id INTEGER NOT NULL REFERENCES warehouse (id) ON DELETE CASCADE,
    PRIMARY KEY (county_id, warehouse_id)
);

-- Maps the postcodes.io "region" to the warehouse(s) serving it.
CREATE TABLE IF NOT EXISTS region_warehouse (
    region       TEXT NOT NULL,
    warehouse_id INTEGER NOT NULL REFERENCES warehouse (id) ON DELETE CASCADE,
    PRIMARY KEY (region, warehouse_id)
);

-- SKU in the modern format: 'C' + 8 digits + '000'.
CREATE TABLE IF NOT EXISTS product (
    id  SERIAL PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE CHECK (sku ~ '^C[0-9]{8}000$')
);

CREATE TABLE IF NOT EXISTS sale (
    id         SERIAL PRIMARY KEY,
    sale_date  DATE NOT NULL,
    product_id INTEGER NOT NULL REFERENCES product (id),
    county_id  INTEGER NOT NULL REFERENCES county (id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0)
);

CREATE INDEX IF NOT EXISTS idx_sale_sale_date ON sale (sale_date);
CREATE INDEX IF NOT EXISTS idx_sale_county_id ON sale (county_id);
CREATE INDEX IF NOT EXISTS idx_sale_product_id ON sale (product_id);
