from enum import Enum
from typing import TYPE_CHECKING

from .constants import CASTLE_MAX_HEALTH

if TYPE_CHECKING:
    from .building import Building, BuildingKind
    from .units.unit import Unit

class Resource(Enum):
    GOLD = 0,
    WOOD = 1,
    IRON = 2,
    GEMS = 3,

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

    def __init__(self):
        self.units = []
        self.buildings: dict[int, Building] = {}
        self.castle_health = CASTLE_MAX_HEALTH
        self.resources = STARTING_RESOURCES.copy()
        self.ready = False

    def can_afford_building(self, building: type[Building]) -> bool:
        return all(self.resources[resource] >= amount for resource, amount in building.COST.items())

    @property
    def building_kinds(self) -> dict[int, BuildingKind]:
        return {slot: building.KIND for slot, building in self.buildings.items()}

    def resource_income(self, resource: Resource) -> int:
        building_income = sum(building.RESOURCE_INCOME.get(resource, 0) for building in self.buildings.values())
        return BASE_RESOURCE_INCOME[resource] + building_income

    @property
    def gold_upkeep(self) -> int:
        return sum(unit.UPKEEP for unit in self.units)
