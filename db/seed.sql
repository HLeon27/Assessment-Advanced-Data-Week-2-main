-- Reference data. Idempotent: safe to run repeatedly.
-- Edit the region mapping here (or in the table) to change warehouse coverage.

INSERT INTO warehouse (region) VALUES
    ('north_east'),
    ('south_east'),
    ('south_west'),
    ('london'),
    ('north_west')
ON CONFLICT DO NOTHING;

-- Keys are the "region" values returned by postcodes.io.
INSERT INTO region_warehouse (region, warehouse_id)
SELECT mapping.region, warehouse.id
FROM (VALUES
    ('North East', 'north_east'),
    ('Yorkshire and The Humber', 'north_east'),
    ('North West', 'north_west'),
    ('South East', 'south_east'),
    ('South West', 'south_west'),
    ('London', 'london')
) AS mapping (region, warehouse_region)
JOIN warehouse ON warehouse.region = mapping.warehouse_region
ON CONFLICT DO NOTHING;
