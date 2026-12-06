from enum import Enum
from msgspec import Struct

from .building import BuildingKind
from .units.unit import UnitType
from .upgrade import UpgradeId


class ActionRejection(Enum):
    UNAVAILABLE = "Action unavailable"
    OUTSIDE_TERRITORY = "Tile outside your territory"
    TILE_OCCUPIED = "Tile is occupied"
    NOT_ENOUGH_GOLD = "Not enough gold"
    NO_UNIT_TO_SELL = "No unit to sell"
    NO_UNIT_TO_UPGRADE = "No unit to upgrade"
    UPGRADE_UNAVAILABLE = "Upgrade unavailable"
    INVALID_BUILDING_SLOT = "Choose one of your building slots"
    BUILDING_SLOT_OCCUPIED = "Building slot is occupied"
    NO_BUILDING_TO_SELL = "No building to sell"
    NO_BUILDING_TO_UPGRADE = "No building to upgrade"
    NOT_ENOUGH_RESOURCES = "Not enough resources"


class PlayerAction(Struct, tag=True):
    pass


class PlaceUnitAction(PlayerAction):
    cell: tuple[int, int]
    unit_type: UnitType


class SellUnitAction(PlayerAction):
    cell: tuple[int, int]


class UpgradeUnitAction(PlayerAction):
    cell: tuple[int, int]
    upgrade: UpgradeId


class PlaceBuildingAction(PlayerAction):
    slot: int
    kind: BuildingKind


class SellBuildingAction(PlayerAction):
    slot: int


class UpgradeBuildingAction(PlayerAction):
    slot: int
    upgrade: UpgradeId


type PreparationAction = (
    PlaceUnitAction | SellUnitAction | UpgradeUnitAction
    | PlaceBuildingAction | SellBuildingAction | UpgradeBuildingAction
)
