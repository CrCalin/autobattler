from enum import Enum
from typing import TYPE_CHECKING

from .constants import CASTLE_MAX_HEALTH

if TYPE_CHECKING:
    from .units.unit import Unit

class Resource(Enum):
    GOLD = 0,
    WOOD = 1,
    IRON = 2,
    GEMS = 3,

STARTING_RESOURCES: dict[Resource, int] = {
    Resource.GOLD: 30,
    Resource.WOOD: 0,
    Resource.IRON: 0,
    Resource.GEMS: 0,
}

BASE_RESOURCE_INCOME: dict[Resource, int] = {
    Resource.GOLD: 10,
    Resource.WOOD: 0,
    Resource.IRON: 0,
    Resource.GEMS: 0,
}

class PlayerState:
    units: list[Unit]

    def __init__(self):
        self.units = []
        self.castle_health = CASTLE_MAX_HEALTH
        self.resources = STARTING_RESOURCES.copy()
        self.ready = False

    @property
    def gold_upkeep(self) -> int:
        return sum(unit.UPKEEP for unit in self.units)
