## TODO: Unify units and buildings

Units and buildings genuinely differ in where they live (a unit stands on a `Tile`, can be mirrored and moves; a building sits in a numbered slot) and what they do (fight vs. produce resources). Keep those differences. The items below are the same logic written twice, which should be shared. Items 1 to 3 belong together and change no game behaviour: check them with the combat hash test. Item 4 changes prices, so it should be its own step.

1. **Share the upgrade system.** [`Unit`](./shared/game/units/unit.py) and [`Building`](./shared/game/building.py) both define the same `upgrades` list, `level`, `available_upgrades()`, `apply_upgrades()` and `_apply_upgrade_effect()`. Move them into a parent class (for example `Upgradable` in [`upgrade.py`](./shared/game/upgrade.py)) that both inherit from, so each subclass only writes its own `_apply_upgrade_effect`.
2. **Share buying upgrades in [`GameState`](./shared/game/game_state.py).** `_upgrade_unit` and `_upgrade_building` are almost identical, and "subtract each resource in the cost" is repeated in several places. Replace them with one `_buy_upgrade(player, thing, upgrade_id)` and a small `_pay(player, cost)` helper.
3. **Make the network snapshots symmetrical.** [`FormationBuilding`](./shared/network.py) has `to_building()`, but units are still rebuilt by hand in [`Preparation`](./client/scenes/game_objects/preparation.py) and [`CombatPlayback`](./client/scenes/combat_playback.py). Give `FormationUnit` a matching `to_unit(tile, game_state)`, and add `from_unit()` / `from_building()` for the [server](./server/client_states/in_match.py) side, so capturing and restoring read the same for both.
4. **Give units a resource cost dict like buildings.** Units cost a bare `COST` in gold, while buildings use `{Resource: amount}`. That is why the shop, `can_buy` and selling each need two versions. Switching units to a cost dict removes those special cases, but touches the shop, balance and server validation.

## TODO: Bugs and cleanup

Small, not exciting, but worth doing before the project is handed in.

1. **A player who disconnects mid-match leaves their opponent stuck.** [`ServerState.remove_client`](./server/server_state.py) only removes the leaving player's own lobby entry and never tells the opponent, whose next Ready then waits for a player who is gone. When a player in a lobby disconnects, end the match with [`finish_match`](./server/server_state.py) and send the opponent a win (or an "opponent left" message). Test it by closing one client mid-round in `run_demo.bat`.
2. **Mutable state defined on the class.** `_clients`, `_matchmaking_queue` and `_lobbies` in [`ServerState`](./server/server_state.py), and `_queueing` in [`MainMenuScene`](./client/scenes/main_menu.py), are created on the class instead of in `__init__`, so every instance would share them. Move them into `__init__` (or `_init_game` for scenes). Also remove the two unused imports in `server_state.py`.
3. **Clean up [`main_menu.py`](./client/scenes/main_menu.py)** like `authenticate.py`: the `match` with only `case _:`, the repeated block for joining and leaving the queue, and the import order.
4. **Balance.** At equal gold, Fighters still beat Tanks, the Fighter upgrades are very strong, and the Mage is only good against Tanks. Tune the numbers in the unit files and re-run fights to compare.

## TODO: Fun ideas

### Visuals (client only, so they can't cause a desync)

1. **Floating damage numbers.** When a hit lands in the fight replay, show the damage (for example "-7") floating up from the target and fading out. [`CombatPlayback`](./client/scenes/combat_playback.py) already records every hit with its position and tick in `Hit`, and fades hit effects with `math.exp`. Good first one.
2. **Flying projectiles.** Rangers and Mages use the same instant arrow line as melee units. Draw a small arrow or fireball that travels from the attacker to the target over the hit's lifetime, using the same linear interpolation that slides units between tiles in `_position_unit_sprites`.
3. **Screen shake when a castle is hit.** Offset the camera by a small random amount that shrinks to zero over about half a second when the castle hit animation plays. A few lines in [`GameScene`](./client/scenes/game.py).
4. **Sound effects.** Use `arcade.load_sound` and `arcade.play_sound` for hits, arrows, buying (a coin sound) and the Victory/Defeat screen. Free sound packs: kenney.nl, freesound.org. Put the files in `client/assets/`.

### Upgrade paths (shared game rules: check them with the combat hash test, and re-check balance)

Each of these is a new branch in an existing unit's or building's upgrade tree, not a new unit or building. Add the IDs to [`UpgradeId`](./shared/game/upgrade.py), the `Upgrade` entries to the class's `UPGRADES`, and the effect in its `_apply_upgrade_effect` (plus any new behaviour it needs in [`Unit`](./shared/game/units/unit.py)).

5. **Healing branch (for example on the Tank or Mage).** Instead of (or as well as) attacking, the unit restores health to the most injured ally in range. Needs a new kind of action or an extra step when the unit attacks, a way to pick the ally (like `_find_target`, but over the unit's own side), and a cap so health never goes above `_max_health`.
6. **Backline-targeting branch (for example "Sniper" on the Ranger, or "Flank" on the Fighter).** The unit ignores the closest enemy and goes for the one farthest back. This changes the key used in `_find_target`, so the upgrade needs a flag the targeting code can check.
7. **Splash damage branch on the Mage.** The Mage's attack also damages enemies next to the target, so it finally has an answer to groups of Fighters. Apply the extra hits in the same tick as the main hit, in a fixed order, so the fight stays deterministic.
8. **Recruitment branch on a building (for example on the Bank).** A building upgrade that helps your army instead of producing resources: units cost less gold, or one free basic unit is placed on an empty tile of your side each round. The cheaper-units version is easier; the free-unit version needs a deterministic rule for which tile it uses.
