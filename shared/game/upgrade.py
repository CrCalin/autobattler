from dataclasses import dataclass
from enum import Enum

from .player_state import Resource


class UpgradeId(Enum):
    FIGHTER_DAMAGE = "fighter_damage"
    FIGHTER_DEFENSE_MELT = "defense_melt"
    FIGHTER_DAMAGE_2 = "fighter_damage_2"
    FIGHTER_DEFENSE_MELT_2 = "defense_melt_2"
    TANK_START = "tank_start"
    TANK_DEFENSE_1 = "tank_defense_1"
    TANK_DEFENSE_2 = "tank_defense_2"
    TANK_HEALTH_1 = "tank_health_1"
    TANK_HEALTH_2 = "tank_health_2"
    MAGE_POWER_1 = "mage_power_1"
    MAGE_POWER_2 = "mage_power_2"
    MAGE_HASTE_1 = "mage_haste_1"
    MAGE_HASTE_2 = "mage_haste_2"
    RANGER_ARROWS_1 = "ranger_arrows_1"
    RANGER_ARROWS_2 = "ranger_arrows_2"
    RANGER_RANGE_1 = "ranger_range_1"
    RANGER_RANGE_2 = "ranger_range_2"
    BANK_INCOME_1 = "bank_income_1"
    BANK_INCOME_2 = "bank_income_2"
    MILL_INCOME_1 = "mill_income_1"
    MILL_INCOME_2 = "mill_income_2"
    MINE_INCOME_1 = "mine_income_1"
    MINE_INCOME_2 = "mine_income_2"


@dataclass(frozen=True)
class Upgrade:
    name: str
    effects: str
    cost: dict[Resource, int]
    prerequisite: UpgradeId | None = None
