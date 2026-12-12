from typing import TYPE_CHECKING

from ..geometry import Tile
from ..player_state import Resource
from ..upgrade import Upgrade, UpgradeId
from .unit import Unit, UnitType

if TYPE_CHECKING:
    from ..game_state import GameState

_DAMAGE_BONUS_POWER_STRIKE = 2
_DAMAGE_BONUS_DEFENSE_MELTER = 10

class Fighter(Unit):
    unit_type = UnitType.FIGHTER
    COST = {Resource.GOLD: 10} # initial cost
    BASE_UPKEEP = 2 # per turn, in gold
    DESCRIPTION = "Basic footsoldier, decent at everything."
    UPGRADES = {
        UpgradeId.FIGHTER_DAMAGE: Upgrade("Power Strike", f"+{_DAMAGE_BONUS_POWER_STRIKE} dmg", {Resource.WOOD: 2}),
        UpgradeId.FIGHTER_DEFENSE_MELT: Upgrade("Defense Melter", f"+{_DAMAGE_BONUS_DEFENSE_MELTER} dmg a_sp/2", {Resource.WOOD: 2}),
        UpgradeId.FIGHTER_DAMAGE_2: Upgrade("Power Strike 2", f"+{_DAMAGE_BONUS_POWER_STRIKE} dmg", {Resource.WOOD: 2}, prerequisite = UpgradeId.FIGHTER_DAMAGE),
        UpgradeId.FIGHTER_DEFENSE_MELT_2: Upgrade("Defense Melter 2", f"+{2 * _DAMAGE_BONUS_DEFENSE_MELTER} dmg a_sp/2", {Resource.WOOD: 2}, prerequisite = UpgradeId.FIGHTER_DEFENSE_MELT),
    }

    def __init__(self, tile: Tile, game_state: GameState) -> None:
        self._move_speed = 10
        self._range = 1.5

        self._attack_speed = 5
        self._damage = 5

        self._max_health = 100
        self._defense = 0
        super().__init__(tile, game_state)

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.FIGHTER_DAMAGE:
                self._damage += _DAMAGE_BONUS_POWER_STRIKE
            case UpgradeId.FIGHTER_DEFENSE_MELT:
                self._damage += _DAMAGE_BONUS_DEFENSE_MELTER
                self._attack_speed *= 2
            case UpgradeId.FIGHTER_DAMAGE_2:
                self._damage += _DAMAGE_BONUS_POWER_STRIKE
            case UpgradeId.FIGHTER_DEFENSE_MELT_2:
                self._damage += 2* _DAMAGE_BONUS_DEFENSE_MELTER
                self._attack_speed *= 2
            case _:
                super()._apply_upgrade_effect(upgrade)
