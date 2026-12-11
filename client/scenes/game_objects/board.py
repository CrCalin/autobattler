from arcade import Sprite

from client.constants import GAME_HEIGHT, GAME_WIDTH
from client.geometry import Position
from shared.game.constants import BOARD_SIZE_X, BOARD_SIZE_Y

BOARD_WIDTH = 256
BOARD_HEIGHT = 192
_BOARD_START_X = GAME_WIDTH / 2 - BOARD_WIDTH / 2
_BOARD_START_Y = GAME_HEIGHT - BOARD_HEIGHT
_BOARD_END_X = _BOARD_START_X + BOARD_WIDTH
_BOARD_END_Y = _BOARD_START_Y - BOARD_HEIGHT

BOARD_CELLS_SIZE_X = BOARD_WIDTH / BOARD_SIZE_X
BOARD_CELLS_SIZE_Y = BOARD_HEIGHT / BOARD_SIZE_Y

class Board(Sprite):
    def __init__(self) -> None:
        super().__init__(
            "client/assets/board.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )

        self.center_y += (GAME_HEIGHT - self.height) / 2 # Align it to the top of the screen

    @staticmethod
    def cell_to_pos(cell_x: int, cell_y: int) -> Position:
        """Returns position in game pixels of a given cell."""
        return Position(
            _BOARD_START_X + (cell_x + 0.5) * BOARD_CELLS_SIZE_X,
            _BOARD_START_Y + (cell_y + 0.5) * BOARD_CELLS_SIZE_Y,
        )
    
    @staticmethod
    def pos_to_cell(pos_x: float, pos_y: float) -> tuple[int, int]:
        return (
            int((pos_x - _BOARD_START_X) // BOARD_CELLS_SIZE_X),
            int((pos_y - _BOARD_START_Y) // BOARD_CELLS_SIZE_Y),
        )
