from arcade import LBWH, Text, color, draw_rect_filled, draw_rect_outline

from client.constants import GAME_HEIGHT, GAME_WIDTH
from client.scenes.game_objects.battlefield import BOARD_CELLS_SIZE_Y, Battlefield
from client.scenes.game_objects.board import BOARD_CELLS_SIZE_X, Board
from shared.game.building import Building
from shared.game.units.unit import Unit
from shared.utils import clamp

_PADDING = 3
_GAP = 2  # space between the tile and the box


class UnitTooltip:
    def __init__(self) -> None:
        self._text = Text(
            "", 0, 0, font_name="Tiny5", font_size=6,
            anchor_x="left", anchor_y="bottom", multiline=True, width=80,
        )

    def draw(self, unit: Unit) -> None:
        self._text.text = "\n".join(unit.stat_lines())

        width = self._text.content_width + 2 * _PADDING
        height = self._text.content_height + 2 * _PADDING

        x, y = Board.cell_to_pos(*unit.get_board_position()) # Tile centre

        left = x + BOARD_CELLS_SIZE_X / 2 + _GAP
        bottom = min(y + BOARD_CELLS_SIZE_Y / 4, GAME_HEIGHT - height)

        box = LBWH(left, bottom, width, height)
        draw_rect_filled(box, (0, 0, 0, 200))
        draw_rect_outline(box, color.WHITE)

        self._text.x = box.left + _PADDING
        self._text.y = box.bottom + _PADDING
        self._text.draw()

class BuildingTooltip:
    def __init__(self) -> None:
        self._text = Text(
            "", 0, 0, font_name="Tiny5", font_size=6,
            anchor_x="left", anchor_y="bottom", multiline=True, width=80,
        )

    def draw(self, battlefield: Battlefield, slot: int, building: Building) -> None:
        self._text.text = "\n".join(building.stat_lines())

        width = self._text.content_width + 2 * _PADDING
        height = self._text.content_height + 2 * _PADDING

        x = battlefield.building_slots[0][slot].center_x
        y = battlefield.building_slots[0][slot].center_y

        left = x + BOARD_CELLS_SIZE_X / 2 + _GAP
        bottom = min(y + BOARD_CELLS_SIZE_Y / 4, GAME_HEIGHT - height)

        box = LBWH(left, bottom, width, height)
        draw_rect_filled(box, (0, 0, 0, 200))
        draw_rect_outline(box, color.WHITE)

        self._text.x = box.left + _PADDING
        self._text.y = box.bottom + _PADDING
        self._text.draw()