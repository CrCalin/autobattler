from arcade import Sprite

from ..board import Board
from shared.game.units.unit import Unit

class UnitSprite(Sprite):
    _unit: Unit

    def __init__(self, unit: Unit):
        x, y = Board.cell_to_pos(unit.get_board_position()[0], unit.get_board_position()[1])
        super().__init__(super().__init__(
            "client/assets/fighter.png",
            scale=1,
            center_x=x,
            center_y=y,
        ))
        self._unit = unit

