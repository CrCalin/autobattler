from enum import Enum
from typing import Literal

from msgspec import Struct


class ActionRejection(Enum):
    UNAVAILABLE = "Action unavailable"
    OUTSIDE_TERRITORY = "Tile outside your territory"
    TILE_OCCUPIED = "Tile is occupied"
    NOT_ENOUGH_GOLD = "Not enough gold"
    NO_UNIT_TO_SELL = "No unit to sell"


class PlayerAction(Struct, tag=True):
    pass


class PlaceUnitAction(PlayerAction):
    cell: tuple[int, int]


class SellUnitAction(PlayerAction):
    cell: tuple[int, int]


class UpgradeUnitAction(PlayerAction):
    cell: tuple[int, int]


class PlaceBuildingAction(PlayerAction):
    slot: int
    kind: Literal["bank", "lumber_mill", "mine"]


class UpgradeBuildingAction(PlayerAction):
    slot: int
    kind: Literal["bank", "lumber_mill", "mine"] | None = None


type PreparationAction = (
    PlaceUnitAction | SellUnitAction | UpgradeUnitAction | PlaceBuildingAction | UpgradeBuildingAction
)
