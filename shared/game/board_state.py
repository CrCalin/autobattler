from typing import TYPE_CHECKING

from .constants import BOARD_SIZE_X, BOARD_SIZE_Y

if TYPE_CHECKING:
    from .units.unit import Unit

class BoardState:
    def __init__(self):
        self._units: list[list[Unit | None]] = [
            [None] * BOARD_SIZE_Y for _ in range(BOARD_SIZE_X)
        ]

    def unit_at(self, cell: tuple[int, int]) -> Unit | None:
        x, y = cell
        return self._units[x][y]

    def add_unit(self, unit: Unit):
        x, y = unit.get_board_position()
        self._units[x][y] = unit
    
    def remove_unit(self, unit: Unit):
        x, y = unit.get_board_position()
        self._units[x][y] = None