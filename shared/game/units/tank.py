from typing import TYPE_CHECKING

from ..geometry import Tile
from ..player_state import Resource
from ..upgrade import Upgrade, UpgradeId
from .unit import Unit, UnitType

if TYPE_CHECKING:
    from ..game_state import GameState

_DEFENSE_BONUS_START = 1
_DEFENSE_BONUS_DEF_1 = 2
_DEFENSE_BONUS_DEF_2 = 3
_HEALTH_BONUS_START = 50
_HEALTH_BONUS_HP_1 = 75
_HEALTH_BONUS_HP_2 = 100

class Tank(Unit):
    unit_type = UnitType.TANK
    COST = {Resource.GOLD: 15} # initial cost
    BASE_UPKEEP = 4 # per turn, in gold
    DESCRIPTION = "Slow and sturdy. High HP and defense, hits hard but rarely."
    UPGRADES = {
        UpgradeId.TANK_START: Upgrade("Even tankier", f"+{_DEFENSE_BONUS_START} def +{_HEALTH_BONUS_START} h", {Resource.IRON: 1}),
        UpgradeId.TANK_DEFENSE_1: Upgrade("Defense path 1", f"+{_DEFENSE_BONUS_DEF_1} def", {Resource.IRON: 1}, prerequisite = UpgradeId.TANK_START),
        UpgradeId.TANK_DEFENSE_2: Upgrade("Defense path 2", f"+{_DEFENSE_BONUS_DEF_2} def", {Resource.IRON: 1}, prerequisite = UpgradeId.TANK_DEFENSE_1),
        UpgradeId.TANK_HEALTH_1: Upgrade("Health path 1", f"+{_HEALTH_BONUS_HP_1} h", {Resource.WOOD: 2}, prerequisite = UpgradeId.TANK_START),
        UpgradeId.TANK_HEALTH_2: Upgrade("Health path 2", f"+{_HEALTH_BONUS_HP_2} h", {Resource.WOOD: 2}, prerequisite = UpgradeId.TANK_HEALTH_1),
    }

    def __init__(self, tile: Tile, game_state: GameState) -> None:
        self._move_speed = 15
        self._range = 1.5 # reaches diagonally, otherwise two Tanks can circle each other forever

        self._attack_speed = 22
        self._damage = 8

        self._max_health = 200
        self._defense = 3
        super().__init__(tile, game_state)

    def _add_health(self, amount: int) -> None:
        self._max_health += amount
        self._health += amount # Apply to current turn too

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.TANK_START:
                self._defense += _DEFENSE_BONUS_START
                self._add_health(_HEALTH_BONUS_START)
            case UpgradeId.TANK_DEFENSE_1:
                self._defense += _DEFENSE_BONUS_DEF_1
            case UpgradeId.TANK_DEFENSE_2:
                self._defense += _DEFENSE_BONUS_DEF_2
            case UpgradeId.TANK_HEALTH_1:
                self._add_health(_HEALTH_BONUS_HP_1)
            case UpgradeId.TANK_HEALTH_2:
                self._add_health(_HEALTH_BONUS_HP_2)
            case _:
                super()._apply_upgrade_effect(upgrade)
