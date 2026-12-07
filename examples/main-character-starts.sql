USE baldurs_git;

WITH latest AS (
    SELECT r.save_id, MAX(r.run_id) AS run_id
    FROM import_runs AS r JOIN community_reports AS cr USING (run_id)
    GROUP BY r.save_id
), session_metadata AS (
    SELECT run_id, MIN(NULLIF(field_value, '')) AS session_id
    FROM save_metadata
    WHERE field_name = 'GameSessionID'
    GROUP BY run_id
)
SELECT p.display_name, p.race, m.session_id,
       MIN(s.saved_at) AS earliest_save, MAX(s.saved_at) AS latest_save, COUNT(*) AS saves
FROM latest AS l
JOIN reported_characters AS p USING (run_id)
JOIN community_save_summary AS s USING (run_id)
LEFT JOIN session_metadata AS m USING (run_id)
WHERE p.display_name LIKE '% (player)'
GROUP BY p.display_name, p.race, m.session_id
ORDER BY earliest_save;
