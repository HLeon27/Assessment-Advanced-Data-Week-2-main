-- Pangolin retail sales schema. Idempotent: safe to run repeatedly.

CREATE TABLE IF NOT EXISTS warehouse (
    id INT GENERATED ALWAYS AS IDENTITY,
    region TEXT NOT NULL UNIQUE,
    PRIMARY KEY (id)
);

-- Populated on demand from the postcodes.io lookup, never hardcoded.
CREATE TABLE IF NOT EXISTS county (
    id INT GENERATED ALWAYS AS IDENTITY,
    name TEXT NOT NULL,
    la_code TEXT NOT NULL UNIQUE,
    PRIMARY KEY (id)
);

-- A county may be served by many warehouses and vice versa.
CREATE TABLE IF NOT EXISTS county_warehouse (
    county_id INT NOT NULL,
    warehouse_id INT NOT NULL,
    PRIMARY KEY (county_id, warehouse_id),
    FOREIGN KEY (county_id) REFERENCES county (id) ON DELETE CASCADE,
    FOREIGN KEY (warehouse_id) REFERENCES warehouse (id) ON DELETE CASCADE
);

-- Maps the postcodes.io "region" to the warehouse(s) serving it.
CREATE TABLE IF NOT EXISTS region_warehouse (
    region TEXT NOT NULL,
    warehouse_id INT NOT NULL,
    PRIMARY KEY (region, warehouse_id),
    FOREIGN KEY (warehouse_id) REFERENCES warehouse (id) ON DELETE CASCADE
);

-- SKU in the modern format: 'C' + 8 digits + '000'.
CREATE TABLE IF NOT EXISTS product (
    id INT GENERATED ALWAYS AS IDENTITY,
    sku TEXT NOT NULL UNIQUE CHECK (sku ~ '^C[0-9]{8}000$'),
    PRIMARY KEY (id)
);

CREATE TABLE IF NOT EXISTS sale (
    id INT GENERATED ALWAYS AS IDENTITY,
    sale_date DATE NOT NULL CHECK (sale_date <= CURRENT_DATE),
    product_id INT NOT NULL,
    county_id INT NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (id),
    FOREIGN KEY (product_id) REFERENCES product (id),
    FOREIGN KEY (county_id) REFERENCES county (id)
);

CREATE INDEX IF NOT EXISTS idx_sale_sale_date ON sale (sale_date);
CREATE INDEX IF NOT EXISTS idx_sale_county_id ON sale (county_id);
CREATE INDEX IF NOT EXISTS idx_sale_product_id ON sale (product_id);
