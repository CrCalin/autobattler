from enum import Enum
from typing import TYPE_CHECKING

from .constants import CASTLE_MAX_HEALTH

if TYPE_CHECKING:
    from .building import Building
    from .units.unit import Unit

class Resource(Enum):
    GOLD = 0
    WOOD = 1
    IRON = 2
    GEMS = 3

STARTING_RESOURCES: dict[Resource, int] = {
    Resource.GOLD: 30,
    Resource.WOOD: 6,
    Resource.IRON: 0,
    Resource.GEMS: 0,
}

BASE_RESOURCE_INCOME: dict[Resource, int] = {
    Resource.GOLD: 10,
    Resource.WOOD: 1,
    Resource.IRON: 1,
    Resource.GEMS: 0,
}

class PlayerState:
    units: list[Unit]

    def __init__(self) -> None:
        self.units = []
        self.buildings: dict[int, Building] = {}
        self.castle_health = CASTLE_MAX_HEALTH
        self.resources = STARTING_RESOURCES.copy()
        self.ready = False

    def can_afford(self, cost: dict[Resource, int]) -> bool:
        return all(self.resources[resource] >= amount for resource, amount in cost.items())

    def resource_income(self, resource: Resource) -> int:
        building_income = sum(building.income.get(resource, 0) for building in self.buildings.values())
        return BASE_RESOURCE_INCOME[resource] + building_income

    def unit_upkeep(self, unit: Unit | type[Unit]) -> int:
        discount = sum(building.upkeep_discount for building in self.buildings.values())
        return max(unit.BASE_UPKEEP - discount, 1)

    @property
    def gold_upkeep(self) -> int:
        return sum(self.unit_upkeep(unit) for unit in self.units)
