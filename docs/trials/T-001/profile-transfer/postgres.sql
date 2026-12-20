-- Independent SQL transcription of the service desk cycles, starting with ticket 1.
CREATE TABLE dispatch.profile___SIZE__ AS
SELECT
    (ARRAY[7,7,NULL,42,9007199254740993]::bigint[])[1+k%5] AS desk_id,
    (ARRAY[42,108,108,NULL,7,2147483648,9223372036854775807]::bigint[])[1+k%7] AS agent_id,
    (ARRAY['Zürich','東京','Québec',NULL,'Zürich',' O''Brien','Remote',''])[1+k%8] AS office,
    (ARRAY['Web','Billing','Web','VIP',NULL,'Unassigned','Billing ',' IT','IT'])[1+k%9] AS queue,
    (ARRAY['High','HIGH','Normal','Normal','Low',NULL,'VIP','','Low','Normal'])[1+k%10] AS priority,
    (ARRAY['Open','Open','open','Closed','Held',NULL,' Open','Open ','New','New','Closed'])[1+k%11] AS status,
    (ARRAY['Web','Phone','Email','Web',NULL,'Chat','Email','web','Remote','','Phone','Web'])[1+k%12] AS channel,
    (ARRAY[NULL,'','O''Brien','Unassigned','東京',' ','Call back',NULL,'Call back ','Call back','VIP',
        'Don''t close','Please call the customer after the overnight backup finishes and confirm the ticket number.'])[1+k%13] AS note
FROM generate_series(0, __SIZE__-1) AS tickets(k);
ANALYZE dispatch.profile___SIZE__;
GRANT SELECT ON dispatch.profile___SIZE__ TO ontaix_reader;
