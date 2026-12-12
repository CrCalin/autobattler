from typing import TYPE_CHECKING

from ..geometry import Tile
from ..player_state import Resource
from ..upgrade import Upgrade, UpgradeId
from .unit import Unit, UnitType

if TYPE_CHECKING:
    from ..game_state import GameState

_DAMAGE_BONUS_POWER_STRIKE = 4
_DAMAGE_BONUS_DEFENSE_MELTER = 15
_DAMAGE_BONUS_CHAMPION = 3
_HEALTH_BONUS_TOUGHNESS = 60
_HEALTH_BONUS_CHAMPION = 40
_LAST_STAND_HEALTH = 80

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
        UpgradeId.FIGHTER_HEALTH: Upgrade("Toughness", f"+{_HEALTH_BONUS_TOUGHNESS} h", {Resource.WOOD: 2}, prerequisite = UpgradeId.FIGHTER_DAMAGE),
        UpgradeId.FIGHTER_CHAMPION: Upgrade("Champion", f"+{_DAMAGE_BONUS_CHAMPION} dmg +{_HEALTH_BONUS_CHAMPION} h", {Resource.GEMS: 1}, prerequisite = UpgradeId.FIGHTER_DAMAGE_2),
        UpgradeId.FIGHTER_LAST_STAND: Upgrade("Last Stand", "survives once", {Resource.GEMS: 1}, prerequisite = UpgradeId.FIGHTER_HEALTH),
        UpgradeId.FIGHTER_LIFESTEAL: Upgrade("Vampire", "heals dmg dealt", {Resource.GEMS: 1}, prerequisite = UpgradeId.FIGHTER_DEFENSE_MELT_2),
    }

    def __init__(self, tile: Tile, game_state: GameState) -> None:
        self._move_speed = 10
        self._range = 1.5

        self._attack_speed = 5
        self._damage = 5

        self._max_health = 105
        self._defense = 0
        self._has_last_stand = False # used up the first time it saves the Fighter
        self._has_lifesteal = False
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
            case UpgradeId.FIGHTER_HEALTH:
                self._add_health(_HEALTH_BONUS_TOUGHNESS)
            case UpgradeId.FIGHTER_CHAMPION:
                self._damage += _DAMAGE_BONUS_CHAMPION
                self._add_health(_HEALTH_BONUS_CHAMPION)
            case UpgradeId.FIGHTER_LAST_STAND:
                self._has_last_stand = True
            case UpgradeId.FIGHTER_LIFESTEAL:
                self._has_lifesteal = True
            case _:
                super()._apply_upgrade_effect(upgrade)

    def attack(self, target: Unit) -> None:
        super().attack(target)
        if self._has_lifesteal and self.alive:
            self.heal(self.damage_to(target))

    def _take_damage(self, damage: int) -> None:
        was_alive = self.alive
        super()._take_damage(damage)
        if self._has_last_stand and was_alive and not self.alive:
            self._has_last_stand = False
            self._health = _LAST_STAND_HEALTH
