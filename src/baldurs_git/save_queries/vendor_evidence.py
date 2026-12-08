"""Check reported stock against the trader flags in decoded save resources."""

import xml.etree.ElementTree as ET

from .location_evidence import area_phrase, attributes, entity_subregion, saved_location_resources


def trader_flags(xml, templates):
    """Yield observed flags and locations for the requested character templates."""
    for _, node in ET.iterparse(xml, events=("end",)):
        if node.tag != "node":
            continue
        if node.get("id") == "Character":
            fields = attributes(node)
            template = (fields.get("CurrentTemplate") or "").lower()
            if template in templates:
                yield template, fields.get("Trader"), fields.get("Level"), fields.get("Translate"), entity_subregion(fields)
        node.clear()


def trader_locations(mysql, run_id, templates):
    """Return locations for candidates with unambiguous positive trader flags."""
    templates = {value.lower() for value in templates if value}
    if not templates:
        return {}
    matches = {template: set() for template in templates}
    for _, xml in saved_location_resources(mysql, run_id):
        for template, flag, level, position, subregion in trader_flags(xml, templates):
            matches[template].add((flag, level, position, subregion))
    return {
        template: {(level, position, subregion) for _, level, position, subregion in facts}
        for template, facts in matches.items()
        if facts and all((flag or "").lower() == "true" for flag, _, _, _ in facts)
    }


def vendor_label(name, locations, zone_names, party_zones):
    name = name or "Unnamed vendor"
    points = {(level, position) for level, position, _ in locations}
    if len(points) == 1:
        level, position = next(iter(points))
        if level:
            subregions = [subregion for _, _, subregion in locations]
            try:
                coordinates = tuple(map(float, (position or "").split()))
                x, _, y = coordinates
            except ValueError:
                return f"{name} {area_phrase(level, zone_names, subregions)}"
            area = area_phrase(level, zone_names, subregions, coordinates, party_zones)
            return f"{name} at X {x:.0f}, Y {y:.0f} {area}"
    return name
