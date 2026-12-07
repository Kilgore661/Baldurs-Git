CREATE DATABASE IF NOT EXISTS baldurs_git CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
USE baldurs_git;

CREATE TABLE IF NOT EXISTS saves (
    save_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    sha256 BINARY(32) NOT NULL UNIQUE,
    byte_length BIGINT UNSIGNED NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS save_files (
    save_id BIGINT UNSIGNED NOT NULL,
    path_sha256 BINARY(32) NOT NULL,
    source_path TEXT NOT NULL,
    PRIMARY KEY (save_id, path_sha256),
    FOREIGN KEY (save_id) REFERENCES saves(save_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS archive_members (
    save_id BIGINT UNSIGNED NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    archive_path TEXT NOT NULL,
    extracted_bytes BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (save_id, ordinal),
    FOREIGN KEY (save_id) REFERENCES saves(save_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS import_runs (
    run_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    save_id BIGINT UNSIGNED NOT NULL,
    imported_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    importer_version INT UNSIGNED NOT NULL,
    decoder_release VARCHAR(128) NOT NULL,
    UNIQUE KEY (run_id, save_id),
    FOREIGN KEY (save_id) REFERENCES saves(save_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS member_results (
    run_id BIGINT UNSIGNED NOT NULL,
    save_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    decode_status ENUM('decoded', 'preserved', 'failed') NOT NULL,
    payload_format ENUM('lsx', 'json', 'binary'),
    payload_sha256 BINARY(32),
    payload_bytes BIGINT UNSIGNED,
    diagnostic TEXT,
    PRIMARY KEY (run_id, member_ordinal),
    FOREIGN KEY (run_id, save_id) REFERENCES import_runs(run_id, save_id),
    FOREIGN KEY (save_id, member_ordinal) REFERENCES archive_members(save_id, ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS member_payload_chunks (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    chunk_ordinal INT UNSIGNED NOT NULL,
    gzip_chunk MEDIUMBLOB NOT NULL,
    PRIMARY KEY (run_id, member_ordinal, chunk_ordinal),
    FOREIGN KEY (run_id, member_ordinal) REFERENCES member_results(run_id, member_ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS save_metadata (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    source_node TEXT,
    field_name TEXT,
    lsf_type TEXT,
    field_value TEXT,
    PRIMARY KEY (run_id, member_ordinal, ordinal),
    FOREIGN KEY (run_id, member_ordinal) REFERENCES member_results(run_id, member_ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS save_info (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    fields JSON NOT NULL,
    PRIMARY KEY (run_id, member_ordinal),
    FOREIGN KEY (run_id, member_ordinal) REFERENCES member_results(run_id, member_ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS quest_progress (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    map_key TEXT,
    objective_id TEXT,
    quest_unlocked BOOLEAN,
    quest_disabled BOOLEAN,
    unlocked_by_step_id TEXT,
    PRIMARY KEY (run_id, member_ordinal, ordinal),
    FOREIGN KEY (run_id, member_ordinal) REFERENCES member_results(run_id, member_ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS quest_steps (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    progress_ordinal INT UNSIGNED NOT NULL,
    kind ENUM('unlocked', 'visited') NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    step_id TEXT,
    PRIMARY KEY (run_id, member_ordinal, progress_ordinal, kind, ordinal),
    FOREIGN KEY (run_id, member_ordinal, progress_ordinal)
        REFERENCES quest_progress(run_id, member_ordinal, ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS quest_categories (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    quest_id TEXT,
    category_id TEXT,
    PRIMARY KEY (run_id, member_ordinal, ordinal),
    FOREIGN KEY (run_id, member_ordinal) REFERENCES member_results(run_id, member_ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS party_members (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    origin TEXT,
    race TEXT,
    character_level INT,
    current_level_xp BIGINT,
    total_xp BIGINT,
    subregion TEXT,
    position JSON,
    PRIMARY KEY (run_id, member_ordinal, ordinal),
    FOREIGN KEY (run_id, member_ordinal) REFERENCES save_info(run_id, member_ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS party_member_classes (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    party_ordinal INT UNSIGNED NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    main_class TEXT,
    subclass TEXT,
    PRIMARY KEY (run_id, member_ordinal, party_ordinal, ordinal),
    FOREIGN KEY (run_id, member_ordinal, party_ordinal)
        REFERENCES party_members(run_id, member_ordinal, ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS story_decodes (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    osiris_version VARCHAR(32),
    database_count INT UNSIGNED,
    diagnostic TEXT,
    PRIMARY KEY (run_id, member_ordinal),
    FOREIGN KEY (run_id, member_ordinal) REFERENCES member_results(run_id, member_ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS story_databases (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    database_index INT UNSIGNED NOT NULL,
    database_name TEXT,
    fact_count INT UNSIGNED NOT NULL,
    PRIMARY KEY (run_id, member_ordinal, database_index),
    KEY (database_name(191)),
    FOREIGN KEY (run_id, member_ordinal) REFERENCES story_decodes(run_id, member_ordinal)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS story_facts (
    run_id BIGINT UNSIGNED NOT NULL,
    member_ordinal INT UNSIGNED NOT NULL,
    database_index INT UNSIGNED NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    typed_columns JSON NOT NULL,
    PRIMARY KEY (run_id, member_ordinal, database_index, ordinal),
    FOREIGN KEY (run_id, member_ordinal, database_index)
        REFERENCES story_databases(run_id, member_ordinal, database_index)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS community_reports (
    run_id BIGINT UNSIGNED PRIMARY KEY,
    parser_sha256 BINARY(32) NOT NULL,
    parser_options JSON NOT NULL,
    report_header JSON NOT NULL,
    FOREIGN KEY (run_id) REFERENCES import_runs(run_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS community_collections (
    run_id BIGINT UNSIGNED NOT NULL,
    collection_id INT UNSIGNED NOT NULL,
    json_path JSON NOT NULL,
    section_name VARCHAR(191) NOT NULL,
    collection_name VARCHAR(191),
    owner_ordinal INT UNSIGNED,
    entry_count INT UNSIGNED NOT NULL,
    PRIMARY KEY (run_id, collection_id),
    KEY (run_id, section_name, collection_name, owner_ordinal),
    FOREIGN KEY (run_id) REFERENCES community_reports(run_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS community_entries (
    run_id BIGINT UNSIGNED NOT NULL,
    collection_id INT UNSIGNED NOT NULL,
    ordinal INT UNSIGNED NOT NULL,
    entry JSON NOT NULL,
    PRIMARY KEY (run_id, collection_id, ordinal),
    FOREIGN KEY (run_id, collection_id) REFERENCES community_collections(run_id, collection_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reported_characters (
    run_id BIGINT UNSIGNED NOT NULL,
    character_ordinal INT UNSIGNED NOT NULL,
    display_name TEXT,
    race TEXT,
    character_level INT,
    xp BIGINT,
    location TEXT,
    at_camp BOOLEAN,
    PRIMARY KEY (run_id, character_ordinal),
    FOREIGN KEY (run_id) REFERENCES community_reports(run_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reported_vendors (
    run_id BIGINT UNSIGNED NOT NULL,
    vendor_ordinal INT UNSIGNED NOT NULL,
    display_name TEXT,
    template_guid VARCHAR(255),
    reported_total BIGINT,
    PRIMARY KEY (run_id, vendor_ordinal),
    FOREIGN KEY (run_id) REFERENCES community_reports(run_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS item_types (
    item_type_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    stats_id VARCHAR(255) NOT NULL,
    template_guid VARCHAR(255) NOT NULL,
    UNIQUE KEY (stats_id, template_guid),
    CHECK (stats_id <> '' OR template_guid <> '')
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS item_observations (
    run_id BIGINT UNSIGNED NOT NULL,
    observation_ordinal INT UNSIGNED NOT NULL,
    item_type_id BIGINT UNSIGNED,
    scope ENUM('carried', 'equipped', 'undetermined', 'camp_chest', 'vendor_stock', 'level_items') NOT NULL,
    character_ordinal INT UNSIGNED,
    vendor_ordinal INT UNSIGNED,
    source_ordinal INT UNSIGNED NOT NULL,
    display_name TEXT,
    category TEXT,
    quantity BIGINT,
    slot_name TEXT,
    PRIMARY KEY (run_id, observation_ordinal),
    KEY (item_type_id, run_id, scope),
    FOREIGN KEY (run_id) REFERENCES community_reports(run_id),
    FOREIGN KEY (item_type_id) REFERENCES item_types(item_type_id),
    FOREIGN KEY (run_id, character_ordinal) REFERENCES reported_characters(run_id, character_ordinal),
    FOREIGN KEY (run_id, vendor_ordinal) REFERENCES reported_vendors(run_id, vendor_ordinal),
    CHECK (
        (scope IN ('carried', 'equipped', 'undetermined') AND character_ordinal IS NOT NULL AND vendor_ordinal IS NULL)
        OR (scope = 'vendor_stock' AND character_ordinal IS NULL AND vendor_ordinal IS NOT NULL)
        OR (scope IN ('camp_chest', 'level_items') AND character_ordinal IS NULL AND vendor_ordinal IS NULL)
    )
) ENGINE=InnoDB;

CREATE OR REPLACE VIEW community_save_summary AS
SELECT run_id,
       JSON_VALUE(report_header, '$.save_info.save_name') AS save_name,
       JSON_VALUE(report_header, '$.save_info.saved_at') AS saved_at,
       JSON_VALUE(report_header, '$.save_info.game_version') AS game_version,
       JSON_VALUE(report_header, '$.save_info.level') AS level_name,
       JSON_VALUE(report_header, '$.save_info.difficulty') AS difficulty,
       JSON_VALUE(report_header, '$.save_info.leader') AS leader,
       JSON_EXTRACT(report_header, '$.save_info') AS summary_fields
FROM community_reports;

CREATE OR REPLACE VIEW community_collection_entries AS
SELECT c.run_id, c.json_path, c.section_name, c.collection_name,
       c.owner_ordinal, e.ordinal, e.entry
FROM community_collections AS c
JOIN community_entries AS e ON e.run_id = c.run_id AND e.collection_id = c.collection_id;

CREATE OR REPLACE VIEW community_characters AS
SELECT run_id, ordinal AS character_ordinal,
       JSON_VALUE(entry, '$.name') AS display_name,
       JSON_VALUE(entry, '$.race') AS race,
       JSON_VALUE(entry, '$.level' RETURNING SIGNED) AS character_level,
       JSON_VALUE(entry, '$.xp' RETURNING SIGNED) AS xp,
       JSON_VALUE(entry, '$.location') AS location,
       JSON_EXTRACT(entry, '$.at_camp') AS at_camp,
       JSON_EXTRACT(entry, '$.abilities') AS abilities,
       JSON_EXTRACT(entry, '$.hp') AS hp,
       JSON_EXTRACT(entry, '$.concentration') AS concentration
FROM community_collection_entries
WHERE section_name = 'characters' AND JSON_LENGTH(json_path) = 1;

CREATE OR REPLACE VIEW community_character_details AS
SELECT run_id, owner_ordinal AS character_ordinal, collection_name AS detail_kind,
       ordinal, entry
FROM community_collection_entries
WHERE section_name = 'characters' AND JSON_LENGTH(json_path) = 3;

CREATE OR REPLACE VIEW community_vendors AS
SELECT run_id, ordinal AS vendor_ordinal,
       JSON_VALUE(entry, '$.name') AS display_name,
       JSON_VALUE(entry, '$.template_guid') AS template_guid,
       JSON_VALUE(entry, '$.total' RETURNING SIGNED) AS reported_total
FROM community_collection_entries
WHERE section_name = 'vendors' AND JSON_LENGTH(json_path) = 1;

CREATE OR REPLACE VIEW community_item_observations AS
SELECT run_id, section_name, collection_name, owner_ordinal, ordinal,
       JSON_VALUE(entry, '$.stats') AS stats_id,
       JSON_VALUE(entry, '$.template_guid') AS template_guid,
       JSON_VALUE(entry, '$.name') AS display_name,
       JSON_VALUE(entry, '$.category') AS category,
       JSON_VALUE(entry, '$.count' RETURNING SIGNED) AS reported_count,
       JSON_VALUE(entry, '$.slot') AS slot_name
FROM community_collection_entries
WHERE (section_name = 'characters' AND collection_name IN ('carried', 'equipped', 'undetermined')
       AND JSON_LENGTH(json_path) = 3)
   OR (section_name = 'vendors' AND collection_name = 'items' AND JSON_LENGTH(json_path) = 3)
   OR (section_name = 'level_items' AND collection_name = 'entries' AND JSON_LENGTH(json_path) = 2)
   OR (section_name = 'camp_chest' AND JSON_LENGTH(json_path) = 1);

CREATE OR REPLACE VIEW community_quest_story_entries AS
SELECT run_id, section_name, collection_name, ordinal, entry
FROM community_collection_entries
WHERE section_name IN ('quests', 'story') AND JSON_LENGTH(json_path) = 2;

CREATE OR REPLACE VIEW import_coverage AS
SELECT r.run_id, r.save_id, a.ordinal AS member_ordinal, a.archive_path,
       a.extracted_bytes, m.decode_status, m.payload_format, m.payload_bytes, m.diagnostic,
       s.osiris_version, s.diagnostic AS story_diagnostic
FROM import_runs AS r
JOIN archive_members AS a ON a.save_id = r.save_id
JOIN member_results AS m ON m.run_id = r.run_id AND m.member_ordinal = a.ordinal
LEFT JOIN story_decodes AS s ON s.run_id = m.run_id AND s.member_ordinal = m.member_ordinal;
