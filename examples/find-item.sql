USE baldurs_git;

SET @item_pattern = '%golem%bell%';

WITH latest AS (
    SELECT r.save_id, MAX(r.run_id) AS run_id
    FROM import_runs AS r JOIN community_reports AS cr USING (run_id)
    GROUP BY r.save_id
)
SELECT l.save_id, s.save_name, s.saved_at, o.display_name AS item, t.stats_id, o.scope, o.quantity,
       c.display_name AS character_name, v.display_name AS vendor_name, v.vendor_ordinal
FROM latest AS l
JOIN community_save_summary AS s USING (run_id)
JOIN item_observations AS o USING (run_id)
LEFT JOIN item_types AS t USING (item_type_id)
LEFT JOIN reported_characters AS c USING (run_id, character_ordinal)
LEFT JOIN reported_vendors AS v USING (run_id, vendor_ordinal)
WHERE LOWER(o.display_name) LIKE LOWER(@item_pattern)
   OR LOWER(t.stats_id) LIKE LOWER(@item_pattern)
ORDER BY s.saved_at, l.save_id, o.observation_ordinal;
