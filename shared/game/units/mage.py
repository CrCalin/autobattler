from typing import TYPE_CHECKING

from ..geometry import Tile
from ..player_state import Resource
from ..upgrade import Upgrade, UpgradeId
from .unit import Unit, UnitType

if TYPE_CHECKING:
    from ..game_state import GameState

_DAMAGE_BONUS_POWER_1 = 6
_DAMAGE_BONUS_POWER_2 = 8
_ATTACK_SPEED_BONUS_HASTE_1 = 0.8 # ticks removed from the attack countdown
_ATTACK_SPEED_BONUS_HASTE_2 = 0.75

class Mage(Unit):
    unit_type = UnitType.MAGE
    COST = {Resource.GOLD: 12} # initial cost
    UPKEEP = 3 # per turn, in gold
    DESCRIPTION = "Fragile caster. Slow, heavy hits that pierce armor."
    UPGRADES = {
        UpgradeId.MAGE_POWER_1: Upgrade("Arcane Power", f"+{_DAMAGE_BONUS_POWER_1} dmg", {Resource.IRON: 1}),
        UpgradeId.MAGE_HASTE_1: Upgrade("Quick Cast", f"+{int(round((1 - _ATTACK_SPEED_BONUS_HASTE_1) * 100))}% a_spd", {Resource.WOOD: 2}),
        UpgradeId.MAGE_POWER_2: Upgrade("Arcane Power 2", f"+{_DAMAGE_BONUS_POWER_2} dmg", {Resource.IRON: 2}, prerequisite = UpgradeId.MAGE_POWER_1),
        UpgradeId.MAGE_HASTE_2: Upgrade("Quick Cast 2", f"+{int(round((1 - _ATTACK_SPEED_BONUS_HASTE_2) * 100))}% a_spd", {Resource.WOOD: 3}, prerequisite = UpgradeId.MAGE_HASTE_1),
    }

    def __init__(self, tile: Tile, game_state: GameState) -> None:
        self._move_speed = 12
        self._range = 2.5

        self._attack_speed = 15
        self._damage = 20

        self._max_health = 80
        self._defense = 0
        super().__init__(tile, game_state)

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.MAGE_POWER_1:
                self._damage += _DAMAGE_BONUS_POWER_1
            case UpgradeId.MAGE_POWER_2:
                self._damage += _DAMAGE_BONUS_POWER_2
            case UpgradeId.MAGE_HASTE_1:
                self._attack_speed = int(round(self._attack_speed * _ATTACK_SPEED_BONUS_HASTE_1))
            case UpgradeId.MAGE_HASTE_2:
                self._attack_speed = int(round(self._attack_speed *_ATTACK_SPEED_BONUS_HASTE_2))
            case _:
                super()._apply_upgrade_effect(upgrade)
