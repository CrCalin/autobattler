from typing import TYPE_CHECKING

from ..player_state import Resource
from ..upgrade import Upgrade, UpgradeId
from .unit import Unit, UnitType

if TYPE_CHECKING:
    from ..game_state import GameState

_DEFENSE_BONUS = 1
_HEALTH_BONUS = 50

class Tank(Unit):
    unit_type = UnitType.TANK
    COST = 15 # initial cost, in gold
    UPKEEP = 4 # per turn, in gold
    UPGRADES = {
        UpgradeId.TANK_DEFENSE: Upgrade("Even tankier", f"+{_DEFENSE_BONUS} dmg +{_HEALTH_BONUS} h", {Resource.IRON: 1}),
    }

    def __init__(self, position: tuple[int, int], game_state: GameState) -> None:
        self._move_speed = 15
        self._range = 1

        self._attack_speed = 20
        self._damage = 7

        self._max_health = 200
        self._defense = 2
        super().__init__(position, game_state)

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.TANK_DEFENSE:
                self._defense += _DEFENSE_BONUS
                self._max_health += _HEALTH_BONUS
            case _:
                super()._apply_upgrade_effect(upgrade)
