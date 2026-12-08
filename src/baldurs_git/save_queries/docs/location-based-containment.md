# Finding items by saved position

## Issue

BG3 gives corpses and containers their own inventories. The existing readers recover inventory links from some saves, including the bundled Quicksave 341 fixture. The resources checked in Nightsong yielded no such links. The aggregate world-item report also omits individual item positions. [Larian’s inventory ownership documentation](https://docs.baldursgate3.game/index.php?title=GetFirstInventoryOwnerCharacter)

## Research question

How often can the existing parsers recover the saved item-to-inventory links for corpses and world containers? Where those links are missing, how accurately does exact position predict membership? For an in-game check, save with one item inside a chest and another on the lid or beside it. Inspect both records for false matches, then check several known chest and corpse inventories for contents the rule misses.

## Prototype rule

Treat an item at the exact saved position of a plausible holder in the same region as a possible inventory match. Use all three stored coordinates for matching and show the map’s X and Y with the region. If an item lines up with multiple holders, each is a candidate. A result might read “Arrow of Roaring Thunder — possibly in a chest at X -31, Y 130 in the Shadow-Cursed Lands region.”

The CLI uses the decoded resources already imported into MySQL. It keeps these matches as search leads. An item at the same position could be inside, on top of, or near the holder. An item sourced from a missing or unrecognised holder could also appear loose.

The search uses the record’s level when present and the level-cache name otherwise. It shows the internal level ID where a readable zone name is unavailable, and omits records with no usable zone or coordinates. It recognises common container types from their item stats, and uses a started, non-recoverable `DYING` status to identify corpse candidates. A loose-item lead requires a record with an explicit map level and no recognised chest, other common container, or character at its position.

The CLI shares a small level-name lookup with vendor results. These are broad map labels. For example, `WLD_Main_A` covers the Wilderness map, including the crash site, Emerald Grove, and Underdark. [Larian’s editor documentation](https://docs.baldursgate3.game/Editor%3A_Navigation) · [BG3 Wiki’s region IDs](https://bg3.wiki/wiki/Area_level) · [Act 3 map examples](https://gist.github.com/tinybike/72fec38ddbbd5bf56043c5db2cf20970)

When a record gives a subregion ID, the CLI resolves it with the community parser’s localized names and shows, for example, “in the Emerald Grove zone of the Wilderness region.” It can also use the subregion recorded for an active party member at the exact same position in the same region. Nearby coordinates alone leave the zone unknown. If an item and a possible holder specify different subregions, the CLI skips that containment lead.

A smoke test against the imported Nightsong save produced corpse, chest, and loose-item leads for `arrow`. One lead was an Arrow of Acid possibly in a chest at X -113, Y -3 in Shadow-Cursed Lands. In-game checks are still needed to measure the accuracy of the rule.
