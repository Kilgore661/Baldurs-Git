"""Run the player-facing menu for queries over the latest imported save."""

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from ..save_state.mysql_bulk_import import default_mysql, mysql_client
from ..save_state.mysql_import import literal
from .location_evidence import LOCATION_SCOPES, load_game_names, saved_location_leads, saved_party_zones
from .vendor_evidence import trader_locations, vendor_label


SCOPE_LABELS = {
    "party": "Current party",
    "camp": "Companions in camp",
    "camp_chest": "Traveller’s Chest",
    "vendor_stock": "Vendors",
    "corpses": "Corpses",
    "living_npcs": "Living NPCs",
    "world_containers": "World containers",
    "loose_items": "Loose in the world",
}

EXTRA_SCOPES = {
    str(number): scope
    for number, scope in enumerate((scope for scope in SCOPE_LABELS if scope != "party"), start=1)
}
SCOPE_FILTERS = {
    "party": "(c.at_camp = 0 AND o.scope IN ('carried', 'equipped', 'undetermined'))",
    "camp": "(c.at_camp = 1 AND o.scope IN ('carried', 'equipped', 'undetermined'))",
    "camp_chest": "o.scope = 'camp_chest'",
    "vendor_stock": "o.scope = 'vendor_stock'",
}
UNAVAILABLE_SCOPES = {
    "living_npcs": "Inventory cannot be checked reliably for this scope with the current import.",
}


def json_rows(mysql, sql):
    return [json.loads(line) for line in mysql.execute(sql=sql).splitlines()]


def latest_save(mysql):
    rows = json_rows(mysql, """
        SELECT JSON_ARRAY(s.run_id, s.save_name, s.saved_at,
                          JSON_TYPE(JSON_EXTRACT(r.report_header, '$.camp_chest')))
        FROM baldurs_git.community_save_summary AS s
        JOIN baldurs_git.community_reports AS r USING (run_id)
        WHERE s.saved_at LIKE '% UTC'
        ORDER BY s.saved_at DESC, s.run_id DESC
        LIMIT 1
    """)
    return rows[0] if rows else None


def matching_effects(path, term):
    """Index the displayed descriptions and effects that contain the search term."""
    table = json.loads(path.read_text(encoding="utf-8-sig"))
    needle = term.casefold()
    matches = {}
    for stats, record in table.items():
        lines = []
        for kind in ("passives", "statuses"):
            for effect in record.get(kind, []):
                lines.append(" — ".join(filter(None, (effect.get("name"), effect.get("desc")))))
        lines.extend(record[field] for field in ("description", "damage") if field in record)
        boosts = record.get("boosts")
        if isinstance(boosts, list):
            lines.extend(boosts)
        for line in lines:
            if isinstance(line, str) and needle in line.casefold():
                matches[stats.lower()] = " ".join(line.split())
                break
    return matches


def item_rows(mysql, run_id, term, scopes, effect_hits, *, partial=False):
    filters = [SCOPE_FILTERS[scope] for scope in scopes if scope in SCOPE_FILTERS]
    if not filters:
        return []
    conditions = " OR ".join(filters)
    term_sql = literal(term)
    if partial:
        match = f"LOCATE(LOWER({term_sql}), LOWER(o.display_name)) > 0"
    else:
        match = f"LOWER(o.display_name) = LOWER({term_sql})"
    if effect_hits:
        ids = ", ".join(literal(stats) for stats in effect_hits)
        match += f" OR LOWER(t.stats_id) IN ({ids})"
    return json_rows(mysql, f"""
        SELECT JSON_ARRAY(
            CASE WHEN o.scope IN ('carried', 'equipped', 'undetermined')
                 THEN IF(c.at_camp = 1, 'camp', 'party') ELSE o.scope END,
            o.display_name, c.display_name, o.scope,
            v.display_name, v.template_guid, t.stats_id
        )
        FROM baldurs_git.item_observations AS o
        LEFT JOIN baldurs_git.item_types AS t USING (item_type_id)
        LEFT JOIN baldurs_git.reported_characters AS c USING (run_id, character_ordinal)
        LEFT JOIN baldurs_git.reported_vendors AS v USING (run_id, vendor_ordinal)
        WHERE o.run_id = {int(run_id)} AND ({conditions})
          AND ({match})
        ORDER BY o.display_name, o.observation_ordinal
    """)


def choose_scopes():
    print("Search starts with members of the current party. Add any of these?")
    for number, scope in EXTRA_SCOPES.items():
        status = " (unavailable)" if scope in UNAVAILABLE_SCOPES else ""
        print(f"  {number}. {SCOPE_LABELS[scope]}{status}")
    while True:
        selection = input("Extra scope numbers, separated by commas, or Enter for party only: ").strip()
        if not selection:
            return ("party",)
        options = selection.replace(",", " ").split()
        if options and all(option in EXTRA_SCOPES for option in options):
            return ("party", *(scope for number, scope in EXTRA_SCOPES.items() if number in options))
        print(f"Choose numbers 1 to {len(EXTRA_SCOPES)}, or press Enter for party only.")


def print_result(message="", *, file=None, flush=False):
    lines = (f"> {line}" for line in message.split("\n"))
    print("\n".join(lines), file=file, flush=flush)


def show_items(mysql, term, scopes, effect_hits=None, *, partial=False):
    save = latest_save(mysql)
    if save is None:
        print_result("No dated saves with community inventory data. Import a save first.")
        return
    run_id, name, saved_at, chest_type = save
    matches = defaultdict(list)
    effect_hits = effect_hits or {}
    for row in item_rows(mysql, run_id, term, scopes, effect_hits, partial=partial):
        matches[row[0]].append(row)
    print_result(f"Latest imported save: {name or 'Unnamed save'} ({saved_at})")

    positions_available = False
    leads = {}
    if LOCATION_SCOPES.intersection(scopes):
        print_result("Checking saved positions...", flush=True)
        try:
            positions_available, leads = saved_location_leads(mysql, run_id, term, effect_hits, partial=partial)
        except (OSError, ValueError, ET.ParseError, EOFError) as error:
            print_result(f"Saved positions could not be checked: {error}", file=sys.stderr)

    for scope in scopes:
        print_result()
        print_result(SCOPE_LABELS[scope])
        if scope in LOCATION_SCOPES:
            if not positions_available:
                print_result("  No usable positions from the decoded save resources.")
            elif not leads.get(scope):
                print_result("  No position-based leads found.")
            for description, effect in sorted(leads.get(scope, ())):
                print_result(f"  {description}")
                if effect:
                    print_result(f"    Effect match: {effect}")
            continue
        if scope in UNAVAILABLE_SCOPES:
            print_result(f"  {UNAVAILABLE_SCOPES[scope]}")
            continue
        if scope == "camp_chest" and chest_type != "ARRAY":
            print_result("  The parser did not report chest contents for this save.")
            continue
        rows = matches[scope]
        if scope == "vendor_stock":
            try:
                if rows:
                    print_result("  Checking saved trader flags...", flush=True)
                traders = trader_locations(mysql, run_id, (row[5] for row in rows))
                if traders:
                    zone_names = load_game_names().get("subregions", {})
                    party_zones = saved_party_zones(mysql, run_id)
            except (OSError, ValueError, ET.ParseError, EOFError) as error:
                print_result(f"  Trader flags could not be checked: {error}", file=sys.stderr)
                continue
            rows = [row for row in rows if (row[5] or "").lower() in traders]
            if rows:
                print_result("  Stock leads based on position. Inventory and trading availability are unconfirmed.")
        if not rows:
            print_result(
                "  No matches reported." if scope != "vendor_stock" else "  No stock leads with a saved trader flag."
            )
        for _, item, owner, observation, vendor, template, stats in rows:
            description = item or "Unnamed matching item"
            if scope in {"party", "camp"}:
                description += f" — {owner or 'Unnamed character'} ({observation})"
            elif scope == "vendor_stock":
                holder = vendor_label(vendor, traders[template.lower()], zone_names, party_zones)
                description += f" — {holder}"
            print_result("  " + description)
            if effect := effect_hits.get((stats or "").lower()):
                print_result(f"    Effect match: {effect}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql", type=Path, default=default_mysql())
    parser.add_argument("--login-path", default="baldurs_git")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument(
        "--effects-data", type=Path,
        default=Path(os.environ.get("BG3_EFFECTS_JSON") or
                     Path(__file__).resolve().parents[3] / ".tools/inventory-check-7f213c/data/effects.json"),
        help="community parser effects.json for optional effect searches",
    )
    args = parser.parse_args()
    mysql = mysql_client(args.mysql, args.login_path, args.port)
    while True:
        print("\nBaldur’s Git\n  1. Find item\n  0. Exit")
        try:
            choice = input("Query: ").strip()
            if choice == "0":
                return 0
            if choice != "1":
                print("Choose 1 or 0.")
                continue
            term = input("Exact item name (prefix with ! for a partial match): ").strip()
            partial = term.startswith("!")
            if partial:
                term = term[1:].strip()
            if not term:
                print("Enter an item name to search.")
                continue
            effect_hits = {}
            if input("Also search item effects and descriptions? [y/N]: ").strip().lower() in {"y", "yes"}:
                try:
                    effect_hits = matching_effects(args.effects_data, term)
                except (OSError, ValueError) as error:
                    print(f"Effect data unavailable ({error}). Searching item names.")
            show_items(mysql, term, choose_scopes(), effect_hits, partial=partial)
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        except (OSError, ValueError) as error:
            print(f"Query failed: {error}", file=sys.stderr)
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
