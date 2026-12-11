from arcade import Sprite

from client.constants import GAME_HEIGHT, GAME_WIDTH
from shared.game.constants import BOARD_SIZE_X, BOARD_SIZE_Y
from shared.game.geometry import Position, Tile

BOARD_WIDTH = 256
BOARD_HEIGHT = 192
_BOARD_START_X = GAME_WIDTH / 2 - BOARD_WIDTH / 2
_BOARD_START_Y = GAME_HEIGHT - BOARD_HEIGHT
_BOARD_END_X = _BOARD_START_X + BOARD_WIDTH
_BOARD_END_Y = _BOARD_START_Y - BOARD_HEIGHT

TILE_WIDTH = BOARD_WIDTH / BOARD_SIZE_X
TILE_HEIGHT = BOARD_HEIGHT / BOARD_SIZE_Y
TILE_SIZE = Position(TILE_WIDTH, TILE_HEIGHT)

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
    def tile_to_position(tile: Tile) -> Position:
        """Returns position in game pixels of the center of a given tile."""
        return Position(
            _BOARD_START_X + (tile.x + 0.5) * TILE_WIDTH,
            _BOARD_START_Y + (tile.y + 0.5) * TILE_HEIGHT,
        )

    @staticmethod
    def position_to_tile(position: Position) -> Tile:
        """Returns the tile under a position in game pixels (it may be off the board)."""
        return Tile(
            int((position.x - _BOARD_START_X) // TILE_WIDTH),
            int((position.y - _BOARD_START_Y) // TILE_HEIGHT),
        )
