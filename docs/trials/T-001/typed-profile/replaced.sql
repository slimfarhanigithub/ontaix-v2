-- Apply after the three tables are populated. Substitute the connector's
-- identifier quotes for __Q__ and its restricted reader for __READER__.
CREATE VIEW dispatch.replaced AS
SELECT passed, inspected_on, bay, asset_id, fee, __Q__group__Q__,
       CASE WHEN inspection_note = 'recheck' THEN 'resample' ELSE inspection_note END AS inspection_note,
       review_slot, closure_note, station_code
FROM dispatch.profile_12000;
GRANT SELECT ON dispatch.replaced TO __READER__;
