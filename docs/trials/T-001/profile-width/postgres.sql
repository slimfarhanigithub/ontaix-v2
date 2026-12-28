CREATE TABLE dispatch.profile___TABLE__ AS
SELECT
    CASE WHEN i % 17 = 0 THEN NULL ELSE (i % 7) - 3 END::bigint AS line_id,
    CASE WHEN i % 19 = 0 THEN NULL ELSE 9007199254740991::bigint + (i % 5) END AS crew_id,
    CASE WHEN i % 20 = 0 THEN NULL
         ELSE 'A-' || lpad(((i + 3) % (CASE WHEN 1 <= __LEVEL__ THEN 12 ELSE 13 END))::text, 2, '0')
              || repeat('x', __WIDTH__ - 4)
    END AS bay,
    CASE WHEN i % 21 = 0 THEN NULL
         ELSE 'B-' || lpad(((i + 6) % (CASE WHEN 2 <= __LEVEL__ THEN 12 ELSE 13 END))::text, 2, '0')
              || repeat('x', __WIDTH__ - 4)
    END AS route,
    CASE WHEN i % 22 = 0 THEN NULL
         ELSE 'C-' || lpad(((i + 9) % (CASE WHEN 3 <= __LEVEL__ THEN 12 ELSE 13 END))::text, 2, '0')
              || repeat('x', __WIDTH__ - 4)
    END AS shift_code,
    CASE WHEN i % 23 = 0 THEN NULL
         ELSE 'D-' || lpad(((i + 12) % (CASE WHEN 4 <= __LEVEL__ THEN 12 ELSE 13 END))::text, 2, '0')
              || repeat('x', __WIDTH__ - 4)
    END AS team,
    CASE WHEN i % 24 = 0 THEN NULL
         ELSE 'E-' || lpad(((i + 15) % (CASE WHEN 5 <= __LEVEL__ THEN 12 ELSE 13 END))::text, 2, '0')
              || repeat('x', __WIDTH__ - 4)
    END AS gate_code,
    CASE WHEN i % 25 = 0 THEN NULL
         ELSE 'F-' || lpad(((i + 18) % (CASE WHEN 6 <= __LEVEL__ THEN 12 ELSE 13 END))::text, 2, '0')
              || repeat('x', __WIDTH__ - 4)
    END AS batch
FROM generate_series(0, __SIZE__ - 1) AS series(i);

ANALYZE dispatch.profile___TABLE__;
GRANT SELECT ON TABLE dispatch.profile___TABLE__ TO ontaix_reader;
