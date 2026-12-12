from typing import TYPE_CHECKING

from ..geometry import Tile
from ..player_state import Resource
from ..upgrade import Upgrade, UpgradeId
from .unit import Unit, UnitType

if TYPE_CHECKING:
    from ..game_state import GameState

_DAMAGE_BONUS_ARROWS_1 = 1
_DAMAGE_BONUS_ARROWS_2 = 2
_DAMAGE_BONUS_ARROWS_3 = 2
_ATTACK_SPEED_BONUS_HASTE = 0.67 # multiplies the ticks between attacks
_RANGE_BONUS_1 = 1
_RANGE_BONUS_2 = 1
_DAMAGE_BONUS_RANGE_1 = 1
_DAMAGE_BONUS_RANGE_2 = 1
_RANGE_BONUS_3 = 1
_DAMAGE_BONUS_RANGE_3 = 2
_DAMAGE_BONUS_HEADSHOT = 3

class Ranger(Unit):
    unit_type = UnitType.RANGER
    COST = {Resource.GOLD: 10} # initial cost
    BASE_UPKEEP = 2 # per turn, in gold
    DESCRIPTION = "Fast archer with long range. Weak arrows bounce off armor."
    UPGRADES = {
        UpgradeId.RANGER_ARROWS_1: Upgrade("Sharp Arrows", f"+{_DAMAGE_BONUS_ARROWS_1} dmg", {Resource.WOOD: 2}),
        UpgradeId.RANGER_RANGE_1: Upgrade("Longbow", f"+{_RANGE_BONUS_1} rng +{_DAMAGE_BONUS_RANGE_1} dmg", {Resource.WOOD: 2}),
        UpgradeId.RANGER_ARROWS_2: Upgrade("Sharp Arrows 2", f"+{_DAMAGE_BONUS_ARROWS_2} dmg", {Resource.IRON: 2}, prerequisite = UpgradeId.RANGER_ARROWS_1),
        UpgradeId.RANGER_HASTE: Upgrade("Rapid Fire", f"+{int(round((1 - _ATTACK_SPEED_BONUS_HASTE) * 100))}% a_spd", {Resource.WOOD: 2}, prerequisite = UpgradeId.RANGER_ARROWS_1),
        UpgradeId.RANGER_ARROWS_3: Upgrade("Sharp Arrows 3", f"+{_DAMAGE_BONUS_ARROWS_3} dmg", {Resource.GEMS: 1}, prerequisite = UpgradeId.RANGER_ARROWS_2),
        UpgradeId.RANGER_RANGE_2: Upgrade("Longbow 2", f"+{_RANGE_BONUS_2} rng +{_DAMAGE_BONUS_RANGE_2} dmg", {Resource.WOOD: 3}, prerequisite = UpgradeId.RANGER_RANGE_1),
        UpgradeId.RANGER_SNIPER: Upgrade("Sniper", "Hits backline", {Resource.IRON: 2}, prerequisite = UpgradeId.RANGER_RANGE_1),
        UpgradeId.RANGER_PIERCING: Upgrade("Armor Piercer", "ignores armor", {Resource.GEMS: 1}, prerequisite = UpgradeId.RANGER_HASTE),
        UpgradeId.RANGER_RANGE_3: Upgrade("Longbow 3", f"+{_RANGE_BONUS_3} rng +{_DAMAGE_BONUS_RANGE_3} dmg", {Resource.GEMS: 1}, prerequisite = UpgradeId.RANGER_RANGE_2),
        UpgradeId.RANGER_HEADSHOT: Upgrade("Headshot", f"+{_DAMAGE_BONUS_HEADSHOT} dmg", {Resource.GEMS: 1}, prerequisite = UpgradeId.RANGER_SNIPER),
    }

    def __init__(self, tile: Tile, game_state: GameState) -> None:
        self._move_speed = 8
        self._range = 3.5

        self._attack_speed = 3
        self._damage = 3

        self._max_health = 75
        self._defense = 0
        super().__init__(tile, game_state)

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.RANGER_ARROWS_1:
                self._damage += _DAMAGE_BONUS_ARROWS_1
            case UpgradeId.RANGER_ARROWS_2:
                self._damage += _DAMAGE_BONUS_ARROWS_2
            case UpgradeId.RANGER_ARROWS_3:
                self._damage += _DAMAGE_BONUS_ARROWS_3
            case UpgradeId.RANGER_HASTE:
                self._attack_speed = int(round(self._attack_speed * _ATTACK_SPEED_BONUS_HASTE))
            case UpgradeId.RANGER_RANGE_1:
                self._range += _RANGE_BONUS_1
                self._damage += _DAMAGE_BONUS_RANGE_1
            case UpgradeId.RANGER_RANGE_2:
                self._range += _RANGE_BONUS_2
                self._damage += _DAMAGE_BONUS_RANGE_2
            case UpgradeId.RANGER_SNIPER:
                self._targets_backline = True
            case UpgradeId.RANGER_PIERCING:
                self._ignores_defense = True
            case UpgradeId.RANGER_RANGE_3:
                self._range += _RANGE_BONUS_3
                self._damage += _DAMAGE_BONUS_RANGE_3
            case UpgradeId.RANGER_HEADSHOT:
                self._damage += _DAMAGE_BONUS_HEADSHOT
            case _:
                super()._apply_upgrade_effect(upgrade)
