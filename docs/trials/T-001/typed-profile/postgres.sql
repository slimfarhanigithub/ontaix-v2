-- PostgreSQL. Substitute only the three inventory sizes from the protocol.
CREATE TABLE dispatch.profile___SIZE__ AS
SELECT
    CASE WHEN i % 17 <> 0 THEN (i / 13) % 2 = 0 END AS passed,
    CASE WHEN i % 19 <> 0 THEN DATE '2026-03-01' + (7*i + 3) % 12 END AS inspected_on,
    CASE WHEN i % 23 <> 0 THEN 10 + (2*i + 1) % 5 END AS bay,
    CASE WHEN i % 29 <> 0 THEN 6400000000::bigint + (3*i + 1) % 7 END AS asset_id,
    (CASE WHEN i % 31 <> 0 THEN 10.50 + 0.25 * ((5*i + 2) % 9) END)::numeric(9,2) AS fee,
    (CASE WHEN i % 37 <> 0 THEN
        (ARRAY['north','west','south','east'])[1 + (i / 3 + 2*i + 1) % 4]
    END)::varchar(12) AS "group",
    CASE WHEN i % 41 <> 0 THEN
        (ARRAY['',' fit','fit ','fit','seal''s edge','recheck'])[1 + (i / 7 + 4*i + 3) % 6]
    END AS inspection_note,
    (CASE WHEN i % 43 <> 0 THEN
        TIMESTAMP '2026-04-01 07:00:00.125' + ((i / 11) % 8) * INTERVAL '1 hour'
    END)::timestamp(3) without time zone AS review_slot,
    NULL::text AS closure_note,
    1 + (2*i) % 13 AS station_code
FROM generate_series(1, __SIZE__) AS source(i);
ANALYZE dispatch.profile___SIZE__;
GRANT SELECT ON dispatch.profile___SIZE__ TO ontaix_reader;
