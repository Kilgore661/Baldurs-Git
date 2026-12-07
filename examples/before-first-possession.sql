USE baldurs_git;

SET @player = 'Aelwen (player)';
SET @session_id = NULL;  -- Set for one named character with several session IDs.
SET @item_stats = 'SHA_SummonGolemBell';

WITH latest AS (
    SELECT r.save_id, MAX(r.run_id) AS run_id
    FROM import_runs AS r JOIN community_reports AS cr USING (run_id)
    GROUP BY r.save_id
), timeline AS (
    SELECT l.save_id, l.run_id, s.save_name, s.saved_at
    FROM latest AS l JOIN community_save_summary AS s USING (run_id)
    WHERE s.saved_at LIKE '% UTC'
      AND EXISTS (
          SELECT 1 FROM reported_characters AS p
          WHERE p.run_id = l.run_id AND p.display_name = @player
      )
      AND (@session_id IS NULL OR EXISTS (
          SELECT 1 FROM save_metadata AS m
          WHERE m.run_id = l.run_id AND m.field_name = 'GameSessionID' AND m.field_value = @session_id
      ))
), possession AS (
    SELECT q.run_id, GROUP_CONCAT(DISTINCT c.display_name ORDER BY c.display_name SEPARATOR ', ') AS holders
    FROM timeline AS q
    JOIN item_observations AS o USING (run_id)
    JOIN item_types AS i USING (item_type_id)
    JOIN reported_characters AS c USING (run_id, character_ordinal)
    WHERE i.stats_id = @item_stats AND o.scope IN ('carried', 'equipped')
    GROUP BY q.run_id
), first_observed AS (
    SELECT MIN(q.saved_at) AS saved_at
    FROM timeline AS q JOIN possession AS p USING (run_id)
), previous_time AS (
    SELECT MAX(q.saved_at) AS saved_at
    FROM timeline AS q CROSS JOIN first_observed AS first
    WHERE q.saved_at < first.saved_at
)
SELECT CASE WHEN p.run_id IS NULL THEN 'previous by time' ELSE 'first recorded possession' END AS checkpoint,
       q.save_name, q.saved_at, p.holders,
       (SELECT MIN(f.source_path) FROM save_files AS f WHERE f.save_id = q.save_id) AS source_path
FROM timeline AS q
LEFT JOIN possession AS p USING (run_id)
CROSS JOIN first_observed AS first
CROSS JOIN previous_time AS previous
WHERE q.saved_at = previous.saved_at OR (q.saved_at = first.saved_at AND p.run_id IS NOT NULL)
ORDER BY q.saved_at, q.save_id;
