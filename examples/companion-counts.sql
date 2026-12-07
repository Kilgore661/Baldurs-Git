USE baldurs_git;

SET @first_player = 'Aelwen (player)';
SET @second_player = 'Glam (player)';

WITH latest AS (
    SELECT r.save_id, MAX(r.run_id) AS run_id
    FROM import_runs AS r JOIN community_reports AS cr USING (run_id)
    GROUP BY r.save_id
), timelines AS (
    SELECT p.run_id, p.display_name AS main_character,
           ROW_NUMBER() OVER (PARTITION BY p.display_name ORDER BY s.saved_at DESC, l.save_id DESC) AS n
    FROM latest AS l
    JOIN reported_characters AS p USING (run_id)
    JOIN community_save_summary AS s USING (run_id)
    WHERE p.display_name IN (@first_player, @second_player)
      AND s.saved_at LIKE '% UTC'
), roster AS (
    SELECT run_id, LOWER(REPLACE(display_name, CHAR(39), '')) AS companion
    FROM reported_characters
)
SELECT t.main_character,
       COUNT(DISTINCT CASE WHEN t.n = 1 THEN r.companion END) AS companions_in_latest_save,
       COUNT(DISTINCT r.companion) AS companions_seen,
       GROUP_CONCAT(DISTINCT r.companion ORDER BY r.companion SEPARATOR ', ') AS reported_roster
FROM timelines AS t
LEFT JOIN roster AS r ON r.run_id = t.run_id
    AND r.companion IN ('astarion', 'gale', 'halsin', 'jaheira', 'karlach', 'laezel',
                        'minsc', 'minthara', 'shadowheart', 'wyll')
GROUP BY t.main_character;
