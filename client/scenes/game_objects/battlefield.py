from collections.abc import Iterable

from arcade import LBWH, XYWH, Sprite, SpriteList, Text, color, draw_rect_filled, draw_rect_outline, draw_texture_rect, load_texture

from client.constants import ENEMY_OUTLINE, FRIENDLY_OUTLINE, GAME_HEIGHT, GAME_WIDTH, INACTIVE_AREA_TINT
from client.scenes.game_objects.board import BOARD_HEIGHT, BOARD_WIDTH, TILE_HEIGHT, TILE_WIDTH, Board
from client.scenes.game_objects.units.unit_sprite import UnitHealthBars, UnitSprite
from shared.game.building import Building, BuildingKind
from shared.game.constants import BOARD_SIZE_X, BOARD_SIZE_Y, BUILDING_COLUMNS, BUILDING_ROWS
from shared.game.geometry import Position, Tile
from shared.game.units.unit import Unit

_BUILDING_SLOT_SIZE = 40
_BUILDING_ICON_SIZE = 32
BUILDING_SLOT_SIZE = Position(_BUILDING_SLOT_SIZE, _BUILDING_SLOT_SIZE)

class Battlefield:
    def __init__(self, background: SpriteList[Sprite]) -> None:
        self._unit_sprites = SpriteList[UnitSprite]()
        self._enemy_unit_sprites = SpriteList[UnitSprite]()
        self._health_bars = UnitHealthBars()
        board = Board()
        self.side_width = GAME_WIDTH / 2 - BOARD_WIDTH / 2
        board_end_y = GAME_HEIGHT - BOARD_HEIGHT
        grid_margin = int((self.side_width - BUILDING_COLUMNS * _BUILDING_SLOT_SIZE) / 2)
        grid_bottom = board_end_y + 1
        self._init_building_slots(grid_margin, grid_bottom)
        self._init_placement_overlays(board_end_y, board.center_x)
        self._add_art(background, board, grid_margin, grid_bottom)
        self._building_textures = {
            BuildingKind.BANK: load_texture("client/assets/bank.png"),
            BuildingKind.MILL: load_texture("client/assets/mill.png"),
            BuildingKind.MINE: load_texture("client/assets/mine.png")}
        self._building_level_label = Text("1", 0, 0, font_name="Tiny5", font_size=6, anchor_x="right", anchor_y="bottom")

    def _init_building_slots(self, grid_margin: int, grid_bottom: float) -> None:
        friendly_slots = [
            LBWH(
                grid_margin + column * _BUILDING_SLOT_SIZE,
                grid_bottom + row * _BUILDING_SLOT_SIZE,
                _BUILDING_SLOT_SIZE, _BUILDING_SLOT_SIZE,
            )
            for row in reversed(range(BUILDING_ROWS))
            for column in range(BUILDING_COLUMNS)
        ]
        enemy_slots = [LBWH(GAME_WIDTH - slot.right, slot.bottom, slot.width, slot.height) for slot in friendly_slots]
        self.building_slots = [friendly_slots, enemy_slots]

    def _init_placement_overlays(self, board_end_y: float, board_center_x: float) -> None:
        self._board_area = LBWH(self.side_width, board_end_y, BOARD_WIDTH, BOARD_HEIGHT)
        self._player_building_area = LBWH(
            0, board_end_y,
            self.side_width, BUILDING_ROWS * _BUILDING_SLOT_SIZE
        )
        self._player_field = LBWH(
            self._player_building_area.right, board_end_y,
            BOARD_WIDTH / 2, BOARD_HEIGHT
        )
        self._enemy_field = LBWH(
            board_center_x, board_end_y,
            BOARD_WIDTH / 2, BOARD_HEIGHT
        )
        self._enemy_building_area = LBWH(
            self._enemy_field.right, board_end_y,
            GAME_WIDTH - self._enemy_field.right, BUILDING_ROWS * _BUILDING_SLOT_SIZE,
        )

    def _add_art(self, background: SpriteList[Sprite], board: Board, grid_margin: int, grid_bottom: float) -> None:
        side_center_x = self.side_width / 2
        background.append(Sprite("client/assets/background1.png", center_x=side_center_x, center_y=board.center_y))
        background.append(Sprite("client/assets/background2.png", center_x=GAME_WIDTH - side_center_x, center_y=board.center_y))
        building_grid = load_texture("client/assets/building_places.png")
        grid_center_x = grid_margin + building_grid.width / 2
        grid_center_y = grid_bottom + building_grid.height / 2
        background.append(Sprite(building_grid, center_x=grid_center_x, center_y=grid_center_y))
        background.append(Sprite(building_grid, center_x=GAME_WIDTH - grid_center_x, center_y=grid_center_y))
        background.append(board)

    @staticmethod
    def friendly_tile_at(position: Position) -> Tile | None:
        tile = Board.position_to_tile(position)
        if 0 <= tile.x < BOARD_SIZE_X // 2 and 0 <= tile.y < BOARD_SIZE_Y:
            return tile
        return None

    def friendly_building_slot_at(self, position: Position) -> int | None:
        # You'd think building slots would be implemented using the Board class, but i'm very very lazy
        for index, slot in enumerate(self.building_slots[0]):
            if slot.point_in_rect(position):
                return index
        return None

    def refresh_units(self, friendly: Iterable[Unit], enemy: Iterable[Unit]) -> None:
        self._unit_sprites.clear()
        self._unit_sprites.extend(UnitSprite(unit) for unit in friendly)
        self._enemy_unit_sprites.clear()
        self._enemy_unit_sprites.extend(UnitSprite(unit, flipped = True) for unit in enemy)

    def draw_units(self) -> None:
        self._unit_sprites.draw(pixelated=True)
        self._enemy_unit_sprites.draw(pixelated=True)
        self._health_bars.draw(self._unit_sprites, default_color=FRIENDLY_OUTLINE)
        self._health_bars.draw(self._enemy_unit_sprites, default_color=ENEMY_OUTLINE)

    def draw_buildings(self, friendly: dict[int, Building], enemy: dict[int, Building]) -> None:
        for slots, buildings in zip(self.building_slots, (friendly, enemy)):
            for index, building in buildings.items():
                texture = self._building_textures.get(building.KIND)
                if texture is not None:
                    slot = slots[index]
                    rect = XYWH(slot.center_x, slot.center_y, _BUILDING_ICON_SIZE, _BUILDING_ICON_SIZE)
                    draw_texture_rect(texture, rect, pixelated=True)
                    self._building_level_label.x = slot.right - 1
                    self._building_level_label.y = slot.bottom + 1
                    self._building_level_label.text = str(building.level)
                    self._building_level_label.draw()

    def draw_opponent_preview_overlay(self) -> None:
        self._draw_enemy_overlay(INACTIVE_AREA_TINT)

    def draw_placement_unit_overlay(self) -> None:
        self._draw_enemy_overlay((255, 0, 0, 80))
        self._draw_player_field_overlay((0, 255, 0, 80))

    def draw_placement_building_overlay(self) -> None:
        self._draw_enemy_overlay((255, 0, 0, 80))
        self._draw_player_building_overlay((0, 255, 0, 80))

    def _draw_enemy_overlay(self, tint: tuple[int, int, int, int]) -> None:
        draw_rect_filled(self._enemy_field, tint)
        draw_rect_filled(self._enemy_building_area, tint)

    def _draw_player_field_overlay(self, tint: tuple[int, int, int, int]) -> None:
        draw_rect_filled(self._player_field, tint)

    def _draw_player_building_overlay(self, tint: tuple[int, int, int, int]) -> None:
        draw_rect_filled(self._player_building_area, tint)

    def draw_sell_overlay(self) -> None:
        draw_rect_filled(self._board_area, (255, 0, 0, 80))
        draw_rect_filled(self._player_building_area, (255, 0, 0, 80))
        draw_rect_filled(self._enemy_building_area, (255, 0, 0, 80))

    @staticmethod
    def highlight_unit(unit: Unit) -> None:
        center = Board.tile_to_position(unit.get_board_tile())
        draw_rect_outline(XYWH(center.x + 2, center.y + 2, TILE_WIDTH - 4, TILE_HEIGHT - 4), color.WHITE)

    def highlight_building_slot(self, slot: int) -> None:
        rect = self.building_slots[0][slot]
        draw_rect_outline(XYWH(rect.center_x, rect.center_y, _BUILDING_ICON_SIZE + 2, _BUILDING_ICON_SIZE + 2), color.WHITE)

    def get_slot_position(self, slot: int) -> Position:
        """Returns the position on the screen of a building slot"""
        rect = self.building_slots[0][slot]
        return Position(rect.center_x, rect.center_y)
