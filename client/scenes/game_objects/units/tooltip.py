from arcade import LBWH, Text, color, draw_rect_filled, draw_rect_outline

from client.constants import GAME_HEIGHT
from client.geometry import Position
from client.scenes.game_objects.battlefield import BOARD_CELLS_SIZE_Y, Battlefield
from client.scenes.game_objects.board import BOARD_CELLS_SIZE_X, Board
from shared.game.building import Building
from shared.game.units.unit import Unit

_PADDING = 3
_GAP = 2  # space between the tile and the box

class Tooltip:
    def __init__(self) -> None:
        self._text = Text(
            "", 0, 0, font_name="Tiny5", font_size=6,
            anchor_x="left", anchor_y="bottom", multiline=True, width=80,
        )

    def draw(self, stat_lines: list[str], position: Position) -> None:
        self._text.text = "\n".join(stat_lines)

        width = self._text.content_width + 2 * _PADDING
        height = self._text.content_height + 2 * _PADDING
        left = position.x + BOARD_CELLS_SIZE_X / 2 + _GAP
        bottom = min(position.y + BOARD_CELLS_SIZE_Y / 4, GAME_HEIGHT - height)

        box = LBWH(left, bottom, width, height)
        draw_rect_filled(box, (0, 0, 0, 200))
        draw_rect_outline(box, color.WHITE)

        self._text.x = box.left + _PADDING
        self._text.y = box.bottom + _PADDING
        self._text.draw()