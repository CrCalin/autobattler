from arcade import LBWH, Text, color, draw_rect_filled, draw_rect_outline

from client.constants import GAME_HEIGHT, GAME_WIDTH
from shared.game.geometry import Position

_PADDING = 3
_GAP = 2  # space between the thing being described and the box


class Tooltip:
    def __init__(self) -> None:
        self._text = Text(
            "", 0, 0, font_name="Tiny5", font_size=6,
            anchor_x="left", anchor_y="bottom", multiline=True, width=120,
        )

    def draw(self, stat_lines: list[str], center: Position, size: Position, *, below: bool = False) -> None:
        """Draw the lines in a box to the right of (or below) the object at `center`, which is `size` wide and tall."""
        self._text.text = "\n".join(stat_lines)

        width = self._text.content_width + 2 * _PADDING
        height = self._text.content_height + 2 * _PADDING
        if below:
            left = min(center.x - width / 2, GAME_WIDTH - width - _GAP)
            bottom = center.y - size.y / 2 - _GAP - height
        else:
            left = center.x + size.x / 2 + _GAP
            bottom = min(center.y + size.y / 4, GAME_HEIGHT - height)

        box = LBWH(left, bottom, width, height)
        draw_rect_filled(box, (0, 0, 0, 200))
        draw_rect_outline(box, color.WHITE)

        self._text.x = box.left + _PADDING
        self._text.y = box.bottom + _PADDING
        self._text.draw()
