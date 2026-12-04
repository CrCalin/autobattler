from typing import TYPE_CHECKING

from ..player_state import Resource
from ..upgrade import Upgrade, UpgradeId
from .unit import Unit, UnitType

if TYPE_CHECKING:
    from ..game_state import GameState

_DAMAGE_BONUS_POWER_STRIKE = 2
_DAMAGE_BONUS_DEFENSE_MELTER = 5

class Fighter(Unit):
    unit_type = UnitType.FIGHTER
    COST = 10 # initial cost, in gold
    UPKEEP = 2 # per turn, in gold
    UPGRADES = {
        UpgradeId.FIGHTER_DAMAGE: Upgrade("Power Strike", f"+{_DAMAGE_BONUS_POWER_STRIKE} dmg", {Resource.WOOD: 2}),
        UpgradeId.FIGHTER_DEFENSE_MELT: Upgrade("Defense Melter", f"+{_DAMAGE_BONUS_DEFENSE_MELTER} dmg Halves atk spd", {Resource.WOOD: 2}),
    }

    def __init__(self, position: tuple[int, int], game_state: GameState) -> None:
        self._move_speed = 10
        self._range = 1.5

        self._attack_speed = 5
        self._damage = 5

        self._max_health = 100
        self._defense = 0
        super().__init__(position, game_state)

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.FIGHTER_DAMAGE:
                self._damage += _DAMAGE_BONUS_POWER_STRIKE
            case UpgradeId.FIGHTER_DEFENSE_MELT:
                self._damage += _DAMAGE_BONUS_DEFENSE_MELTER
                self._attack_speed *= 2
            case _:
                super()._apply_upgrade_effect(upgrade)
