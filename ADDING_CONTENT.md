## TODO: Fun ideas

### Upgrade paths (shared game rules: check them with the combat hash test, and re-check balance)

Each of these is a new branch in an existing unit's or building's upgrade tree, not a new unit or building. Add the IDs to [`UpgradeId`](./shared/game/upgrade.py), the `Upgrade` entries to the class's `UPGRADES`, and the effect in its `_apply_upgrade_effect` (plus any new behaviour it needs in [`Unit`](./shared/game/units/unit.py)).

1. **Healing branch (for example on the Tank or Mage).** Instead of (or as well as) attacking, the unit restores health to the most injured ally in range. Needs a new kind of action or an extra step when the unit attacks, a way to pick the ally (like `_find_target`, but over the unit's own side), and a cap so health never goes above `_max_health`.
2. **Recruitment branch on a building (for example on the Bank).** A building upgrade that helps your army instead of producing resources: units cost less gold, or one free basic unit is placed on an empty tile of your side each round. The cheaper-units version is easier; the free-unit version needs a deterministic rule for which tile it uses.
