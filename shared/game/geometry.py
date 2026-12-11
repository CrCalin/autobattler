from typing import NamedTuple

from .constants import BOARD_SIZE_X


# A tile on the board, counted in tiles from the bottom-left corner.
class Tile(NamedTuple):
    x: int
    y: int

    def mirrored(self) -> Tile:
        """The same tile seen from the other side of the board (both players see their own side on the left)."""
        return Tile(BOARD_SIZE_X - 1 - self.x, self.y)


# Position on the screen, in game pixels. Only the client draws, so only the client uses it.
class Position(NamedTuple):
    x: float
    y: float
