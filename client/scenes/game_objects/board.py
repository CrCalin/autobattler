from typing import TYPE_CHECKING

from arcade import Sprite

from client.constants import GAME_HEIGHT, GAME_WIDTH
if TYPE_CHECKING:
    from client.scenes.game_objects.units.unit_sprite import UnitSprite
from shared.game.board_state import BoardState
from shared.game.units.unit import Unit

BOARD_WIDTH = 256
BOARD_HEIGHT = 192
BOARD_START_X = GAME_WIDTH / 2 - BOARD_WIDTH / 2
BOARD_START_Y = GAME_HEIGHT - BOARD_HEIGHT
BOARD_END_X = BOARD_START_X + BOARD_WIDTH
BOARD_END_Y = BOARD_START_Y - BOARD_HEIGHT

BOARD_CELLS_X = 8
BOARD_CELLS_Y = 6

BOARD_CELLS_SIZE_X = 32
BOARD_CELLS_SIZE_Y = 32

class Board(Sprite):
    _state: BoardState
    _unit_sprites: dict[Unit, UnitSprite] = {}

    def __init__(self):
        super().__init__(
            "client/assets/board.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )

        self._state = BoardState()
        self.center_y += (GAME_HEIGHT - self.height) / 2 # Align it to the top of the screen

    @staticmethod
    def cell_to_pos(cell_x, cell_y):
        return BOARD_START_X + cell_x * BOARD_CELLS_SIZE_X, BOARD_START_Y + cell_y * BOARD_CELLS_SIZE_Y
    
    @staticmethod
    def pos_to_cell(pos_x, pos_y):
        return (pos_x - BOARD_START_X) // BOARD_CELLS_SIZE_X, (pos_y - BOARD_START_Y) // BOARD_CELLS_SIZE_Y