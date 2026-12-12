from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from typing import ClassVar

from .player_state import Resource


class UpgradeId(Enum):
    FIGHTER_DAMAGE = "fighter_damage"
    FIGHTER_DEFENSE_MELT = "defense_melt"
    FIGHTER_DAMAGE_2 = "fighter_damage_2"
    FIGHTER_DEFENSE_MELT_2 = "defense_melt_2"
    FIGHTER_HEALTH = "fighter_health"
    FIGHTER_CHAMPION = "fighter_champion"
    FIGHTER_LAST_STAND = "fighter_last_stand"
    FIGHTER_LIFESTEAL = "fighter_lifesteal"
    TANK_START = "tank_start"
    TANK_DEFENSE_1 = "tank_defense_1"
    TANK_DEFENSE_2 = "tank_defense_2"
    TANK_HEALTH_1 = "tank_health_1"
    TANK_HEALTH_2 = "tank_health_2"
    TANK_DAMAGE = "tank_damage"
    TANK_COLOSSUS = "tank_colossus"
    TANK_THORNS = "tank_thorns"
    TANK_WARLORD = "tank_warlord"
    MAGE_POWER_1 = "mage_power_1"
    MAGE_POWER_2 = "mage_power_2"
    MAGE_HASTE_1 = "mage_haste_1"
    MAGE_HASTE_2 = "mage_haste_2"
    MAGE_SPLASH = "mage_splash"
    MAGE_BIGGER_SPLASH = "mage_bigger_splash"
    MAGE_HEAL = "mage_heal"
    MAGE_POWER_3 = "mage_power_3"
    MAGE_HASTE_3 = "mage_haste_3"
    MAGE_INFERNO = "mage_inferno"
    MAGE_HEAL_2 = "mage_heal_2"
    RANGER_ARROWS_1 = "ranger_arrows_1"
    RANGER_ARROWS_2 = "ranger_arrows_2"
    RANGER_ARROWS_3 = "ranger_arrows_3"
    RANGER_HASTE = "ranger_haste"
    RANGER_RANGE_1 = "ranger_range_1"
    RANGER_RANGE_2 = "ranger_range_2"
    RANGER_SNIPER = "ranger_sniper"
    RANGER_PIERCING = "ranger_piercing"
    RANGER_RANGE_3 = "ranger_range_3"
    RANGER_HEADSHOT = "ranger_headshot"
    BANK_INCOME_1 = "bank_income_1"
    BANK_INCOME_2 = "bank_income_2"
    BANK_UPKEEP = "bank_upkeep"
    BANK_INCOME_3 = "bank_income_3"
    BANK_UPKEEP_2 = "bank_upkeep_2"
    MILL_INCOME_1 = "mill_income_1"
    MILL_INCOME_2 = "mill_income_2"
    MILL_TRADE = "mill_trade"
    MILL_INCOME_3 = "mill_income_3"
    MILL_TRADE_2 = "mill_trade_2"
    MINE_INCOME_1 = "mine_income_1"
    MINE_INCOME_2 = "mine_income_2"
    MINE_GOLD = "mine_gold"
    MINE_INCOME_3 = "mine_income_3"
    MINE_GOLD_2 = "mine_gold_2"


@dataclass(frozen=True)
class Upgrade:
    name: str
    effects: str
    cost: dict[Resource, int]
    prerequisite: UpgradeId | None = None


class Upgradable:
    """Anything with an upgrade tree. Units and buildings both inherit from this."""
    UPGRADES: ClassVar[dict[UpgradeId, Upgrade]] = {}

    def __init__(self) -> None:
        self.upgrades: list[UpgradeId] = [] # in the order they were bought

    @property
    def level(self) -> int:
        return 1 + len(self.upgrades)

    def available_upgrades(self) -> dict[UpgradeId, Upgrade]:
        last_upgrade = self.upgrades[-1] if self.upgrades else None
        return {
            key: upgrade
            for key, upgrade in self.UPGRADES.items()
            if upgrade.prerequisite is last_upgrade and key not in self.upgrades
        }

    def apply_upgrades(self, upgrades: Sequence[UpgradeId]) -> None:
        for upgrade in upgrades:
            if upgrade not in self.available_upgrades():
                raise ValueError(f"{upgrade.name} is unavailable for {type(self).__name__}")
            self._apply_upgrade_effect(upgrade)
            self.upgrades.append(upgrade)

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        """Each unit and building overrides this with its own effects."""
        raise ValueError(f"{upgrade.name} has no effect defined for {type(self).__name__}")
