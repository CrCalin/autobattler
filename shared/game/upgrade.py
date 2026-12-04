from dataclasses import dataclass
from enum import Enum

from .player_state import Resource


class UpgradeId(Enum):
    FIGHTER_DAMAGE = "fighter_damage"
    FIGHTER_DEFENSE_MELT = "defense_melt"
    FIGHTER_DAMAGE_2 = "fighter_damage 2"
    FIGHTER_DEFENSE_MELT_2 = "defense_melt 2"
    TANK_START = "tank_start"
    TANK_DEFENSE_1 = "tank_defense 1"
    TANK_DEFENSE_2 = "tank_defense 2"
    TANK_HEALTH_1 = "tank_health 1"
    TANK_HEALTH_2 = "tank_health 2"


@dataclass(frozen=True)
class Upgrade:
    name: str
    effects: str
    cost: dict[Resource, int]
    prerequisite: UpgradeId | None = None
