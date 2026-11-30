from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .units.unit import Unit

class Resource(Enum):
    GOLD = 0,
    WOOD = 1,
    IRON = 2,
    GEMS = 3,

class PlayerState:
    units: list[Unit]
    resources: dict[Resource, int] = {
        Resource.GOLD: 0,
        Resource.WOOD: 0,
        Resource.IRON: 0,
        Resource.GEMS: 0,
    }