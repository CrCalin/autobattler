import math

from arcade import (
    LBWH, MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, Sprite, SpriteList, Text, color,
    draw_rect_filled, draw_rect_outline,
)
from arcade.types import Rect

from client.constants import GAME_HEIGHT, GAME_WIDTH
from client import scenes
from client.scenes.game_objects.board import BOARD_HEIGHT, BOARD_WIDTH, Board
from client.scenes.game_objects.units.unit_sprite import UnitSprite
from shared.game.constants import BOARD_SIZE_X, BOARD_SIZE_Y
from shared.game.game_state import GameState
from shared.game.units.unit import Unit


class GameScene(scenes.Scene):
    def _init_game(self):
        board = Board()

        buy_menu_sprite = Sprite(
            "client/assets/buy_menu.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )
        buy_menu_sprite.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen
        shop_left = buy_menu_sprite.center_x - buy_menu_sprite.width / 2
        self.shop_slots = [
            LBWH(shop_left + x, y, 18, 18)
            for x in (5, 64)
            for y in (5, 25)
        ]
        self.selected_slot: Rect | None = None
        self.game_state = GameState()
        self.unit_sprites = SpriteList[UnitSprite]()

        buildings_panel = Sprite(
            "client/assets/buildings_panel.png",
            scale=1,
            center_x=0,
            center_y=GAME_HEIGHT / 2,
        )
        buildings_panel.center_x += buildings_panel.width / 2
        buildings_panel.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen
        resource_panel = Sprite(
            "client/assets/resource_panel.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )
        resource_panel.center_x += buy_menu_sprite.width / 2 + math.ceil(resource_panel.width / 2)
        resource_panel.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen

        board_start_x = GAME_WIDTH / 2 - BOARD_WIDTH / 2
        board_end_y = GAME_HEIGHT - BOARD_HEIGHT
        self.enemy_field = LBWH(board.center_x, board_end_y, BOARD_WIDTH / 2, BOARD_HEIGHT)
        self.unit_shop_text = list[Text]()
        self.unit_shop_text.append(Text(
            "Cost: $10\nUpkeep: $2",
            x=board_start_x + 25, # yes these are hardcoded, no i dont care
            y=board_end_y - 6,
            font_size=6,
            font_name="Tiny5",
            anchor_x="left",
            anchor_y="top",
            multiline=True,
            width=40
        ))
        self.unit_shop_text.append(Text(
            "Cost: $10\nUpkeep: $3",
            x=board_start_x + 25, # yes these are hardcoded, no i dont care
            y=board_end_y - 26,
            font_size=6,
            font_name="Tiny5",
            anchor_x="left",
            anchor_y="top",
            multiline=True,
            width=40
        ))
        self.unit_shop_text.append(Text(
            "Cost: $11\nUpkeep: $2",
            x=board_start_x + 85, # yes these are hardcoded, no i dont care
            y=board_end_y - 6,
            font_size=6,
            font_name="Tiny5",
            anchor_x="left",
            anchor_y="top",
            multiline=True,
            width=40
        ))
        self.unit_shop_text.append(Text(
            "Cost: $11\nUpkeep: $3",
            x=board_start_x + 85, # yes these are hardcoded, no i dont care
            y=board_end_y - 26,
            font_size=6,
            font_name="Tiny5",
            anchor_x="left",
            anchor_y="top",
            multiline=True,
            width=40
        ))

        for text in self.unit_shop_text:
            text.label.set_style("margin_bottom", -1)

        self.background = SpriteList()
        self.background.append(board)
        self.background.append(buy_menu_sprite)
        self.background.append(buildings_panel)
        self.background.append(resource_panel)

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int):
        if button == MOUSE_BUTTON_RIGHT:
            self.selected_slot = None
            return
        if button != MOUSE_BUTTON_LEFT:
            return

        world_x, world_y, _ = self.camera.unproject((x, y))
        for slot in self.shop_slots:
            if slot.point_in_rect((world_x, world_y)):
                self.selected_slot = slot
                return

        if self.selected_slot is None:
            return
        cell_x, cell_y = Board.pos_to_cell(world_x, world_y)
        if not (0 <= cell_x < BOARD_SIZE_X // 2 and 0 <= cell_y < BOARD_SIZE_Y):
            return
        cell = (cell_x, cell_y)
        if any(sprite.unit.get_board_position() == cell for sprite in self.unit_sprites):
            return

        self.unit_sprites.append(UnitSprite(Unit(cell, self.game_state)))
        self.selected_slot = None

    def draw_scene(self):
        self.background.draw(pixelated=True)
        self.unit_sprites.draw(pixelated=True)
        if self.selected_slot is not None:
            draw_rect_filled(self.enemy_field, (255, 0, 0, 80))
            draw_rect_outline(self.selected_slot, color.WHITE)
        for text in self.unit_shop_text:
            text.draw()
