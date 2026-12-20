CREATE TABLE dispatch.profile___TABLE__ (
    line_id BIGINT,
    crew_id BIGINT,
    bay VARCHAR(96),
    route VARCHAR(96),
    shift_code VARCHAR(96),
    team VARCHAR(96),
    gate_code VARCHAR(96),
    batch VARCHAR(96)
) DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;

INSERT INTO dispatch.profile___TABLE__ (
    line_id, crew_id, bay, route, shift_code, team, gate_code, batch
)
WITH RECURSIVE numbers(i) AS (
    SELECT 0
    UNION ALL
    SELECT i + 1 FROM numbers WHERE i + 1 < __SIZE__
)
SELECT
    IF(MOD(i, 17) = 0, NULL, MOD(i, 7) - 3),
    IF(MOD(i, 19) = 0, NULL, 9007199254740991 + MOD(i, 5)),
    IF(MOD(i, 20) = 0, NULL, CONCAT('A-', LPAD(MOD(i + 3,  IF(1 <= __LEVEL__, 12, 13)), 2, '0'), REPEAT('x', __WIDTH__ - 4))),
    IF(MOD(i, 21) = 0, NULL, CONCAT('B-', LPAD(MOD(i + 6,  IF(2 <= __LEVEL__, 12, 13)), 2, '0'), REPEAT('x', __WIDTH__ - 4))),
    IF(MOD(i, 22) = 0, NULL, CONCAT('C-', LPAD(MOD(i + 9,  IF(3 <= __LEVEL__, 12, 13)), 2, '0'), REPEAT('x', __WIDTH__ - 4))),
    IF(MOD(i, 23) = 0, NULL, CONCAT('D-', LPAD(MOD(i + 12, IF(4 <= __LEVEL__, 12, 13)), 2, '0'), REPEAT('x', __WIDTH__ - 4))),
    IF(MOD(i, 24) = 0, NULL, CONCAT('E-', LPAD(MOD(i + 15, IF(5 <= __LEVEL__, 12, 13)), 2, '0'), REPEAT('x', __WIDTH__ - 4))),
    IF(MOD(i, 25) = 0, NULL, CONCAT('F-', LPAD(MOD(i + 18, IF(6 <= __LEVEL__, 12, 13)), 2, '0'), REPEAT('x', __WIDTH__ - 4)))
FROM numbers;

ANALYZE TABLE dispatch.profile___TABLE__;
GRANT SELECT ON dispatch.profile___TABLE__ TO 'ontaix_reader'@'127.0.0.1';
