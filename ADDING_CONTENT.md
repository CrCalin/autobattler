# Adding game content

The content lives in `shared/game` so the client the server can both read them.

## Unit classes

1. Use the matching `UnitType` in [`unit.py`](./shared/game/units/unit.py). When units would arrive at a tile at the same time, the higher numeric class value wins. The current order is Tank > Fighter > Mage > Ranger.
2. Make a `Unit` subclass in [`shared/game/units`](./shared/game/units/README.md). Use [`Fighter`](./shared/game/units/fighter.py) as a template. Set the instance stats before calling `super().__init__()` because it initializes current health from max health. Move and attack speeds are countdowns in ticks, so lower values are faster.
3. Register the class in `UNIT_TYPES` in [`units/__init__.py`](./shared/game/units/__init__.py). The shop and the server both use that mapping.
4. The sprite should already exist in [`client/assets`](./client/assets/README.md) with the lowercased enum name, like `fighter.png`. [`UnitSprite`](./client/scenes/game_objects/units/unit_sprite.py) loads it by name.

## Unit upgrades

1. Add an `UpgradeId` in [`upgrade.py`](./shared/game/upgrade.py). Add its `Upgrade` entry to the class's `UPGRADES` dict. The panel displays its name, effects, and cost. The prerequisite controls when it appears.
2. Set `prerequisite` to the previous upgrade's ID. The first upgrade uses `None`. At a fork, give both choices the same prerequisite. The unit exposes only the successors of its last purchase, so choosing a branch locks out its sibling. Currently, the UI is only built to handle 2 upgrades, so don't add more than that.
3. Apply the effect in the class's `_apply_upgrade_effect()`. See the example in [`fighter.py`](./shared/game/units/fighter.py) for a stat change. For an ability, wire it into the relevant functions, or override any functions which need overriding. Remembar to make combat choices deterministic so the playback hashes agree.
4. Use a cost dict such as `{Resource.WOOD: 2}`. For a future gem-only final upgrade, the entire cost is `{Resource.GEMS: 1}`. The [upgrade panel](./client/scenes/game_objects/upgrade_panel.py) reads costs and descriptions from the entry and has room for two choices side by side.

[`GameState`](./shared/game/game_state.py) checks the selected unit, path, and cost for each `UpgradeUnitAction`. [`FormationUnit`](./shared/network.py) carries the type and ordered upgrade IDs, which the clients replay to rebuild the stats for combat and the next preparation phase.

## Buildings

1. Add a `Building` subclass in [`building.py`](./shared/game/building.py) with its `KIND`, construction `COST`, and `RESOURCE_INCOME` per round. Use [`Bank`](./shared/game/building.py) as the example. Lumber Mill and Mine already have enum values and shop slots. Consider splitting into multiple files if [`building.py`](./shared/game/building.py) gets too big.
2. Register the class in `BUILDING_TYPES`. This enables purchase validation, prices, and affordability in the shop.
3. Load the sprite in the building texture mapping in [`battlefield.py`](./client/scenes/game_objects/battlefield.py).

[`PlayerState`](./shared/game/player_state.py) adds building production to base income. [`GameState`](./shared/game/game_state.py) applies it at round settlement and refunds the original construction cost when the building is sold.

## Building upgrades

Building upgrades still need their action handling, UI, and round sync. `UpgradeBuildingAction` is currently a placeholder in [`player_action.py`](./shared/game/player_action.py).

1. Give buildings their own purchased upgrade IDs and derive their level from the number bought plus one. Reuse `Upgrade` for costs, descriptions, and prerequisites. Keep the effects on the instance. For production upgrades, have `PlayerState.resource_income()` read each building's effective income, while `COST` remains the construction price used for selling.
2. Give `UpgradeBuildingAction` a slot and an `UpgradeId`, and handle it in [`GameState.apply_player_action()`](./shared/game/game_state.py). Check the slot, the building, the available upgrade, and the player's resources before applying the effect and charging the cost. This puts the action on the same path for local preview, undo, and server validation.
3. In [`GameScene`](./client/scenes/game.py), select an occupied friendly building slot and pass its upgrades to the existing `UpgradePanel`. Queue an `UpgradeBuildingAction` when the player buys one. Pass the building level to [`Battlefield`](./client/scenes/game_objects/battlefield.py) in place of its placeholder `1`.
4. Extend [`RoundResultEvent.buildings`](./shared/network.py) to carry the kind and ordered upgrade IDs for each occupied slot. Fill that snapshot on the [server](./server/client_states/in_match.py) and rebuild the buildings and their upgrades in [`Preparation`](./client/scenes/game_objects/preparation.py). The opponent preview should show the same levels from the last round.
