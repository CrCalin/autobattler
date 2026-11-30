from arcade import Sprite

from ..board import Board
from shared.game.units.unit import Unit

class UnitSprite(Sprite):
    def __init__(self, unit: Unit):
        x, y = Board.cell_to_pos(*unit.get_board_position())
        super().__init__(
            "client/assets/fighter.png",
            scale=1.5,
            center_x=x,
            center_y=y,
        )
        self.unit = unit

