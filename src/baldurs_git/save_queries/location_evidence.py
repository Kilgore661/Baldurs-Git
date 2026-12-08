"""Find possible item holders by exact saved position within a level."""

import base64
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import gzip
import json
import os
from pathlib import Path
import re
import struct
from tempfile import SpooledTemporaryFile
import xml.etree.ElementTree as ET


LOCATION_SCOPES = {"corpses", "world_containers", "loose_items"}
AREA_NAMES = {
    "BGO_Main_A": "Rivington and Wyrm’s Crossing",
    "CRE_AstralPlane_E_Art": "Astral Plane",
    "CRE_Main_A": "Rosymorn Monastery and Mountain Pass",
    "CTY_Main_A": "Lower City",
    "IRN_Main_A": "Iron Throne",
    "SCL_Main_A": "Shadow-Cursed Lands",
    "WLD_Main_A": "Wilderness",
}
CONTAINER_STATS = re.compile(r"^OBJ_(chest|crate|barrel|sack|basket|trunk)(?:_|$)", re.IGNORECASE)
DEFAULT_GAME_DATA = Path(__file__).resolve().parents[3] / ".tools/inventory-check-7f213c/data/gamedata.json"


def saved_location_resources(mysql, run_id):
    """Yield each decoded Globals or LevelCache resource and its archive path."""
    members = mysql.execute(sql=f"""
        SELECT member_ordinal, archive_path
        FROM baldurs_git.import_coverage
        WHERE run_id = {int(run_id)} AND payload_format = 'lsx'
          AND (LOWER(archive_path) = 'globals.lsf' OR LOWER(archive_path) LIKE 'levelcache/%')
        ORDER BY member_ordinal
    """)
    for line in members.splitlines():
        ordinal, archive_path = line.split("\t", 1)
        chunks = mysql.execute(sql=f"""
            SELECT REPLACE(TO_BASE64(gzip_chunk), CHAR(10), '')
            FROM baldurs_git.member_payload_chunks
            WHERE run_id = {int(run_id)} AND member_ordinal = {int(ordinal)}
            ORDER BY chunk_ordinal
        """)
        if not chunks:
            continue
        with SpooledTemporaryFile(max_size=2 * 1024 * 1024) as compressed:
            for encoded in chunks.splitlines():
                compressed.write(base64.b64decode(encoded, validate=True))
            compressed.seek(0)
            with gzip.GzipFile(fileobj=compressed, mode="rb") as xml:
                yield archive_path, xml


@dataclass(frozen=True)
class Entity:
    kind: str
    level: str
    position: tuple[Decimal, Decimal, Decimal]
    stats: str
    template: str
    on_map: bool
    corpse: bool
    subregion: str


def attributes(node):
    return {attr.get("id"): attr.get("value", "") for attr in node.findall("attribute")}


def entity_subregion(fields):
    return (fields.get("SubRegion") or fields.get("Subregion")
            or fields.get("CurrentSubRegion") or fields.get("CurrentSubregion") or "")


def party_position_key(position):
    # SaveInfo emits full floats and LSX emits shortened representations of the same float32 values.
    return struct.pack("<3f", *position)


def saved_party_zones(mysql, run_id):
    """Index the subregion IDs SaveInfo reports at active party positions."""
    rows = mysql.execute(sql=f"""
        SELECT JSON_ARRAY(JSON_UNQUOTE(JSON_EXTRACT(s.fields, '$."Current Level"')),
                          p.position, p.subregion)
        FROM baldurs_git.party_members AS p
        JOIN baldurs_git.save_info AS s USING (run_id, member_ordinal)
        WHERE p.run_id = {int(run_id)} AND p.position IS NOT NULL AND p.subregion <> ''
    """)
    zones = defaultdict(set)
    for line in rows.splitlines():
        level, position, subregion = json.loads(line)
        if (level and isinstance(position, list) and len(position) == 3
                and all(type(value) in (float, int) for value in position) and any(position)):
            try:
                zones[level, party_position_key(position)].add(subregion)
            except OverflowError:
                continue
    return zones


def area_phrase(level, zone_names, subregions, position=None, party_zones=None):
    """Format a named zone when its recorded ID resolves unambiguously."""
    region = AREA_NAMES.get(level, level)
    known_ids = {subregion for subregion in subregions if subregion}
    if not known_ids and position and party_zones:
        try:
            known_ids = party_zones.get((level, party_position_key(position)), set())
        except OverflowError:
            pass
    if len(known_ids) == 1 and (zone := zone_names.get(next(iter(known_ids)))):
        return f"in the {zone} zone of the {region} region"
    return f"in the {region} region"


def load_game_names():
    data_path = Path(os.environ.get("BG3_GAMEDATA_JSON") or DEFAULT_GAME_DATA)
    if data_path.is_file():
        return json.loads(data_path.read_text(encoding="utf-8-sig"))
    return {"guid": {}, "stats": {}, "subregions": {}}


def located_entities(xml, archive_path):
    cache_level = Path(archive_path).stem if archive_path.lower().startswith("levelcache/") else ""
    entity = None
    for event, node in ET.iterparse(xml, events=("start", "end")):
        if node.tag != "node":
            continue
        if event == "start":
            if entity is None and node.get("id") in {"Character", "Item"}:
                entity = node
            continue
        if node is entity:
            entity = None
            fields = attributes(node)
            on_map = bool(fields.get("Level"))
            level = fields.get("Level") or cache_level
            try:
                position = tuple(map(Decimal, fields.get("Translate", "").split()))
            except InvalidOperation:
                position = ()
            if level and len(position) == 3 and all(value.is_finite() for value in position) and any(position):
                kind = node.get("id")
                corpse = kind == "Character" and any(
                    status.get("ID") == "DYING" and status.get("IsRecoverable") == "False"
                    and status.get("Started") == "True"
                    for status in (attributes(child) for child in node.iterfind(".//node[@id='STATUS']"))
                )
                yield Entity(kind, level, position, fields.get("Stats", ""),
                             fields.get("CurrentTemplate", ""), on_map, corpse, entity_subregion(fields))
        if entity is None:
            node.clear()


def location_leads(resources, term, effect_hits, names, party_zones=None, *, partial=False):
    """Return whether decoded data was usable and the leads grouped by scope."""
    entities_at = defaultdict(set)
    for archive_path, xml in resources:
        for entity in located_entities(xml, archive_path):
            entities_at[entity.level, entity.position].add(entity)

    leads = defaultdict(set)
    needle = term.casefold()
    zone_names = names.get("subregions", {})
    for (level, position), entities in entities_at.items():
        x, _, y = position
        coordinates = f"at X {x:.0f}, Y {y:.0f}"
        for item in entities:
            if item.kind != "Item" or not item.stats:
                continue
            name = names["guid"].get(item.template) or names["stats"].get(item.stats) or item.stats
            effect = effect_hits.get(item.stats.lower())
            item_name = name.casefold()
            name_matches = needle in item_name if partial else needle == item_name
            if not name_matches and not effect:
                continue

            has_holder = False
            for holder in entities - {item}:
                if item.subregion and holder.subregion and item.subregion != holder.subregion:
                    continue
                if holder.kind == "Character":
                    has_holder = True
                    if holder.corpse:
                        person = names["guid"].get(holder.template)
                        corpse = f"the body of {person}" if person else "a corpse"
                        area = area_phrase(level, zone_names, (item.subregion, holder.subregion), position, party_zones)
                        leads["corpses"].add((f"{name} — possibly on {corpse} {coordinates} {area}", effect or ""))
                elif holder.on_map and (container := CONTAINER_STATS.match(holder.stats)):
                    if (holder.stats, holder.template) == (item.stats, item.template):
                        continue
                    has_holder = True
                    kind = container[1].lower()
                    area = area_phrase(level, zone_names, (item.subregion, holder.subregion), position, party_zones)
                    leads["world_containers"].add((f"{name} — possibly in a {kind} {coordinates} {area}", effect or ""))

            if item.on_map and not has_holder and not CONTAINER_STATS.match(item.stats):
                area = area_phrase(level, zone_names, (item.subregion,), position, party_zones)
                leads["loose_items"].add((f"{name} — possibly loose {coordinates} {area}", effect or ""))
    return bool(entities_at), leads


def saved_location_leads(mysql, run_id, term, effect_hits, *, partial=False):
    return location_leads(saved_location_resources(mysql, run_id), term, effect_hits,
                          load_game_names(), saved_party_zones(mysql, run_id), partial=partial)
