from enum import Enum
from typing import ClassVar

from .player_state import Resource


class BuildingKind(Enum):
    BANK = "bank"
    LUMBER_MILL = "lumber_mill"
    MINE = "mine"


# ClassVar means static class variable
class Building:
    KIND: ClassVar[BuildingKind]
    COST: ClassVar[dict[Resource, int]]
    RESOURCE_INCOME: ClassVar[dict[Resource, int]] = {}


class Bank(Building):
    KIND = BuildingKind.BANK
    COST = {Resource.WOOD: 3}
    RESOURCE_INCOME = {Resource.GOLD: 3}


BUILDING_TYPES: dict[BuildingKind, type[Building]] = {Bank.KIND: Bank}
