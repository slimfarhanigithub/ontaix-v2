-- MySQL. BIT(1) maps to Boolean in Trino. Preserve trailing spaces with NO PAD.
CREATE TABLE dispatch.profile___SIZE__ (
    passed BIT(1), inspected_on DATE, bay INT, asset_id BIGINT,
    fee DECIMAL(9,2), `group` VARCHAR(12), inspection_note VARCHAR(24),
    review_slot DATETIME(3), closure_note VARCHAR(24), station_code INT
) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
INSERT INTO dispatch.profile___SIZE__
WITH RECURSIVE numbers(i) AS (SELECT 1 UNION ALL SELECT i+1 FROM numbers WHERE i<__SIZE__)
SELECT
    IF(i%17=0, NULL, (i DIV 13)%2=0),
    IF(i%19=0, NULL, DATE_ADD('2026-03-01', INTERVAL ((7*i+3)%12) DAY)),
    IF(i%23=0, NULL, 10+(2*i+1)%5),
    IF(i%29=0, NULL, 6400000000+(3*i+1)%7),
    IF(i%31=0, NULL, 10.50+0.25*((5*i+2)%9)),
    IF(i%37=0, NULL, ELT(1+((i DIV 3)+2*i+1)%4,'north','west','south','east')),
    IF(i%41=0, NULL, ELT(1+((i DIV 7)+4*i+3)%6,'',' fit','fit ','fit','seal''s edge','recheck')),
    IF(i%43=0, NULL, DATE_ADD('2026-04-01 07:00:00.125', INTERVAL ((i DIV 11)%8) HOUR)),
    NULL, 1+(2*i)%13
FROM numbers;
ANALYZE TABLE dispatch.profile___SIZE__;
GRANT SELECT ON dispatch.profile___SIZE__ TO 'ontaix_reader'@'127.0.0.1';
