INSERT INTO reported_characters
SELECT run_id, character_ordinal, display_name, race, character_level, xp, location,
       CASE JSON_UNQUOTE(at_camp) WHEN 'true' THEN 1 WHEN 'false' THEN 0 END
FROM community_characters
WHERE run_id = @run_id;

INSERT INTO reported_vendors
SELECT run_id, vendor_ordinal, display_name, template_guid, reported_total
FROM community_vendors
WHERE run_id = @run_id;

INSERT INTO item_types (stats_id, template_guid)
SELECT DISTINCT COALESCE(stats_id, '') COLLATE utf8mb4_bin,
                COALESCE(template_guid, '') COLLATE utf8mb4_bin
FROM community_item_observations
WHERE run_id = @run_id
  AND (COALESCE(stats_id, '') <> '' OR COALESCE(template_guid, '') <> '')
ORDER BY 1, 2
ON DUPLICATE KEY UPDATE item_type_id = item_types.item_type_id;

INSERT INTO item_observations
SELECT obs.run_id,
       ROW_NUMBER() OVER (ORDER BY obs.section_name, obs.collection_name, obs.owner_ordinal, obs.ordinal) - 1,
       t.item_type_id,
       CASE obs.section_name
           WHEN 'characters' THEN obs.collection_name
           WHEN 'vendors' THEN 'vendor_stock'
           ELSE obs.section_name
       END,
       CASE WHEN obs.section_name = 'characters' THEN obs.owner_ordinal END,
       CASE WHEN obs.section_name = 'vendors' THEN obs.owner_ordinal END,
       obs.ordinal, obs.display_name, obs.category, obs.reported_count, obs.slot_name
FROM community_item_observations AS obs
LEFT JOIN item_types AS t ON t.stats_id = COALESCE(obs.stats_id, '') COLLATE utf8mb4_bin
                         AND t.template_guid = COALESCE(obs.template_guid, '') COLLATE utf8mb4_bin
WHERE obs.run_id = @run_id;
