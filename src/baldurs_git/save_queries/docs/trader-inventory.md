# Trader inventory requirement

A player asking where to buy an item needs the trader's name, an identifiable area, and evidence from the selected save that the item is in that trader’s inventory and that trading is available.

Store inventory membership as a relationship between an item instance, its container, and the owning character instance in one save. A trade-stock marker and the ability to trade are separate facts. This matters when a corpse retains a trader flag or a position-based match associates an item with the wrong character. Record the evidence for each fact so an unresolved one can stay unknown.

The existing reader can recover container membership and ownership from some saves. In the bundled Quicksave 341 fixture it linked items to character instances through those records. For Nightsong it recovered zero inventory owners and container maps from the global and cached level resources. The CLI therefore presents its current position-based matches as stock leads.

## What the Osiris API tells us

Osiris is a scripting language used by BG3 and its mods. The “Full Definitions” section gives the actual signature used by a script in the running game. `GenerateItems` takes a player and a trader, regenerates trade stock, and adds the generated items to the trader’s inventory. `CanTrade` reports whether trading with the character can be initiated through dialogue. [Introduction to Osiris](https://docs.baldursgate3.game/Scripting%3A_Introduction_to_Osiris) · [GenerateItems](https://docs.baldursgate3.game/index.php?title=GenerateItems) · [CanTrade](https://docs.baldursgate3.game/index.php?title=CanTrade)

The MySQL importer reads an offline `.lsv` through the existing parsers. These API definitions describe live game behaviour and leave open which corresponding records the parsers can recover from a saved snapshot.

## Open questions and validation

- Determine when the existing parsers can link a saved item to its container and owning character. Establish why those links were unavailable for Nightsong.
- Check whether the parsed data distinguishes merchandise from other items held by a trader, and whether it gives enough evidence to determine if the player can trade with that character.
- Validate the joins against known in-game inventories and trading availability. Use Quartermaster Talli and the two Astral Plane corpses in Nightsong to check whether the search separates confirmed stock from position-based leads.
- Show the trader’s name and area or level when known. Show coordinates only with a known area or level.
