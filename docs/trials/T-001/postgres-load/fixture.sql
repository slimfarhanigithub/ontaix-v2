-- Generated sources for the disposable, isolated PostgreSQL 16.10 experiment.
-- Use only inside a dedicated test database with a separately provisioned
-- read-only role. The observer and fixture setup use separate privileges.
CREATE EXTENSION pg_stat_statements;
CREATE SCHEMA dispatch;
CREATE TABLE dispatch.batches AS SELECT i, (i%4)::integer AS band, ((17*i+3)%97)::integer AS cents
FROM generate_series(1,12000) AS series(i);
ANALYZE dispatch.batches;
CREATE VIEW dispatch.rollup AS WITH wait AS MATERIALIZED (SELECT pg_sleep(0.35))
SELECT i, band, cents FROM dispatch.batches CROSS JOIN wait;
CREATE VIEW dispatch.delayed AS WITH wait AS MATERIALIZED (SELECT pg_sleep(3.0))
SELECT i, band, cents FROM dispatch.batches CROSS JOIN wait;

CREATE VIEW dispatch.profile_keys AS
SELECT i, band,
   CASE WHEN i % 7 = 0 THEN NULL WHEN i % 3 = 0 THEN 'Express' WHEN i % 3 = 1 THEN 'Standard' ELSE '' END AS tier,
   CASE WHEN i % 11 = 0 THEN NULL ELSE i % 5 = 0 END AS "group",
   DATE '2024-02-25' + (i % 12) AS service_date,
   NULL::integer AS all_null,
   i%13 AS excluded
FROM dispatch.rollup;

GRANT USAGE ON SCHEMA dispatch TO ontaix_reader;
GRANT SELECT ON dispatch.rollup, dispatch.delayed, dispatch.profile_keys TO ontaix_reader;
