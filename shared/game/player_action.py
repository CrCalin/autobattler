from typing import Literal

from msgspec import Struct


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
