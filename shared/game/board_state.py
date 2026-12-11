from typing import TYPE_CHECKING

from .constants import BOARD_SIZE_X, BOARD_SIZE_Y
from .geometry import Tile

if TYPE_CHECKING:
    from .units.unit import Unit

class BoardState:
    def __init__(self) -> None:
        self._units: list[list[Unit | None]] = [
            [None] * BOARD_SIZE_Y for _ in range(BOARD_SIZE_X)
        ]

    def unit_at(self, tile: Tile) -> Unit | None:
        return self._units[tile.x][tile.y]

    def add_unit(self, unit: Unit) -> None:
        tile = unit.get_board_tile()
        self._units[tile.x][tile.y] = unit
    
    def remove_unit(self, unit: Unit) -> None:
        tile = unit.get_board_tile()
        self._units[tile.x][tile.y] = None