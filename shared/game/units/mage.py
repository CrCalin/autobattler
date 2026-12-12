from typing import TYPE_CHECKING, NamedTuple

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
_SPLASH_DAMAGE_DIVISOR = 3
_STARTING_HEAL_AMOUNT = 8
_DAMAGE_BONUS_POWER_3 = 14
_ATTACK_SPEED_BONUS_HASTE_3 = 0.67
_INFERNO_DAMAGE_DIVISOR = 2
_DAMAGE_BONUS_INFERNO = 4
_HEAL_BONUS_2 = 8


class SplashTarget(NamedTuple):
    unit: Unit
    damage: int


class Mage(Unit):
    unit_type = UnitType.MAGE
    COST = {Resource.GOLD: 12} # initial cost
    BASE_UPKEEP = 3 # per turn, in gold
    DESCRIPTION = "Fragile caster. Slow, heavy hits that pierce armor."
    UPGRADES = {
        UpgradeId.MAGE_POWER_1: Upgrade("Arcane Power", f"+{_DAMAGE_BONUS_POWER_1} dmg", {Resource.IRON: 1}),
        UpgradeId.MAGE_HASTE_1: Upgrade("Quick Cast", f"+{int(round((1 - _ATTACK_SPEED_BONUS_HASTE_1) * 100))}% a_spd", {Resource.WOOD: 2}),
        UpgradeId.MAGE_POWER_2: Upgrade("Arcane Power 2", f"+{_DAMAGE_BONUS_POWER_2} dmg", {Resource.IRON: 2}, prerequisite = UpgradeId.MAGE_POWER_1),
        UpgradeId.MAGE_HASTE_2: Upgrade("Quick Cast 2", f"+{int(round((1 - _ATTACK_SPEED_BONUS_HASTE_2) * 100))}% a_spd", {Resource.WOOD: 3}, prerequisite = UpgradeId.MAGE_HASTE_1),
        UpgradeId.MAGE_SPLASH: Upgrade("Area of effect", f"1/{_SPLASH_DAMAGE_DIVISOR} dmg nearby", {Resource.IRON: 3}, prerequisite = UpgradeId.MAGE_POWER_1),
        UpgradeId.MAGE_BIGGER_SPLASH: Upgrade("Bigger splash!", f"+0.5 splash rad", {Resource.IRON: 3}, prerequisite = UpgradeId.MAGE_SPLASH),
        UpgradeId.MAGE_HEAL: Upgrade("Mending", "heals ally +8", {Resource.WOOD: 2, Resource.IRON: 2}, prerequisite = UpgradeId.MAGE_HASTE_1),
        UpgradeId.MAGE_POWER_3: Upgrade("Arcane Power 3", f"+{_DAMAGE_BONUS_POWER_3} dmg", {Resource.GEMS: 1}, prerequisite = UpgradeId.MAGE_POWER_2),
        UpgradeId.MAGE_HASTE_3: Upgrade("Quick Cast 3", f"+{int(round((1 - _ATTACK_SPEED_BONUS_HASTE_3) * 100))}% a_spd", {Resource.GEMS: 1}, prerequisite = UpgradeId.MAGE_HASTE_2),
        UpgradeId.MAGE_INFERNO: Upgrade("Inferno", f"+{_DAMAGE_BONUS_INFERNO} dmg 1/{_INFERNO_DAMAGE_DIVISOR} aoe", {Resource.GEMS: 1}, prerequisite = UpgradeId.MAGE_BIGGER_SPLASH),
        UpgradeId.MAGE_HEAL_2: Upgrade("Mending 2", f"heals ally +{_STARTING_HEAL_AMOUNT + _HEAL_BONUS_2}", {Resource.GEMS: 1}, prerequisite = UpgradeId.MAGE_HEAL),
    }

    def __init__(self, tile: Tile, game_state: GameState) -> None:
        self._move_speed = 12
        self._range = 2.5

        self._attack_speed = 15
        self._damage = 20

        self._max_health = 80
        self._defense = 0

        self.splash_radius = 1.5 # in tiles, includes diagonals
        self.has_splash = False
        self._splash_divisor = _SPLASH_DAMAGE_DIVISOR
        self.splash_hits: list[SplashTarget] = [] # for drawing damage numbers

        self.has_heal = False
        self.heal_amount = _STARTING_HEAL_AMOUNT
        self.healed_ally: Unit | None = None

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
            case UpgradeId.MAGE_SPLASH:
                self.has_splash = True
            case UpgradeId.MAGE_BIGGER_SPLASH:
                self.splash_radius += 0.5
            case UpgradeId.MAGE_HEAL:
                self.has_heal = True
            case UpgradeId.MAGE_POWER_3:
                self._damage += _DAMAGE_BONUS_POWER_3
            case UpgradeId.MAGE_HASTE_3:
                self._attack_speed = int(round(self._attack_speed * _ATTACK_SPEED_BONUS_HASTE_3))
            case UpgradeId.MAGE_INFERNO:
                self._splash_divisor = _INFERNO_DAMAGE_DIVISOR
                self._damage += _DAMAGE_BONUS_INFERNO
            case UpgradeId.MAGE_HEAL_2:
                self.heal_amount += _HEAL_BONUS_2
            case _:
                super()._apply_upgrade_effect(upgrade)

    def attack(self, target: Unit) -> None:
        super().attack(target)

        if self.has_heal:
            self._heal_ally()
        
        if not self.has_splash:
            return

        self.splash_hits.clear()

        for enemy in self._game_state.enemy_of_unit(self).units:
            if enemy == target:
                continue # don't hit the same unit with the AOE

            if target._distance_to(enemy) > self.splash_radius:
                continue

            damage = max(self._damage // self._splash_divisor - enemy._defense, 1)
            enemy._take_damage(damage)
            self.splash_hits.append(SplashTarget(enemy, damage))

    def _heal_ally(self) -> None:
        self.healed_ally = None
        
        ally_list: list[Unit] = []
        for ally in self._game_state.owner_of_unit(self).units:
            if ally.alive and ally.health_fraction < 1 and self._in_range(ally):
                ally_list.append(ally)

        if not ally_list:
            return

        target = min(ally_list, key=lambda ally: (ally.health_fraction, ally.get_board_tile()))
        target.heal(self.heal_amount)
        self.healed_ally = target
