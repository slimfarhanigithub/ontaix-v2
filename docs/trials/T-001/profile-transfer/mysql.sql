-- Null cases take the default branch. The binary NO PAD collation retains significant spaces.
CREATE TABLE dispatch.profile___SIZE__ (
    desk_id BIGINT, agent_id BIGINT, office VARCHAR(32), queue VARCHAR(32),
    priority VARCHAR(32), status VARCHAR(32), channel VARCHAR(32), note VARCHAR(128)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin;
INSERT INTO dispatch.profile___SIZE__
WITH RECURSIVE numbers(i) AS (SELECT 0 UNION ALL SELECT i+1 FROM numbers WHERE i+1<__SIZE__)
SELECT
    CASE i%5 WHEN 0 THEN 7 WHEN 1 THEN 7 WHEN 3 THEN 42 WHEN 4 THEN 9007199254740993 END,
    CASE i%7 WHEN 0 THEN 42 WHEN 1 THEN 108 WHEN 2 THEN 108 WHEN 4 THEN 7
        WHEN 5 THEN 2147483648 WHEN 6 THEN 9223372036854775807 END,
    ELT(i%8+1,'Zürich','東京','Québec',NULL,'Zürich',' O''Brien','Remote',''),
    ELT(i%9+1,'Web','Billing','Web','VIP',NULL,'Unassigned','Billing ',' IT','IT'),
    ELT(i%10+1,'High','HIGH','Normal','Normal','Low',NULL,'VIP','','Low','Normal'),
    ELT(i%11+1,'Open','Open','open','Closed','Held',NULL,' Open','Open ','New','New','Closed'),
    ELT(i%12+1,'Web','Phone','Email','Web',NULL,'Chat','Email','web','Remote','','Phone','Web'),
    ELT(i%13+1,NULL,'','O''Brien','Unassigned','東京',' ','Call back',NULL,'Call back ','Call back','VIP',
        'Don''t close','Please call the customer after the overnight backup finishes and confirm the ticket number.')
FROM numbers;
ANALYZE TABLE dispatch.profile___SIZE__;
GRANT SELECT ON dispatch.profile___SIZE__ TO 'ontaix_reader'@'127.0.0.1';
