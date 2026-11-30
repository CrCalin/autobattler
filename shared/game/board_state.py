from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from .units.unit import Unit

class BoardState:
    _units: list[list[Unit | None]] = [[None] * 8] * 6

    def add_unit(self, unit: Unit):
        x, y = unit.get_board_position()
        self._units[x][y] = unit
    
    def remove_unit(self, unit: Unit):
        x, y = unit.get_board_position()
        self._units[x][y] = None