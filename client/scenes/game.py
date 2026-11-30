from arcade import Sprite, SpriteList, Text, color

from client.constants import GAME_HEIGHT, GAME_WIDTH
from client import scenes


class GameScene(scenes.Scene):
    def _init_game(self):
        lawn_sprite = Sprite(
            "client/assets/board.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )
        lawn_sprite.center_y += (GAME_HEIGHT - lawn_sprite.height) / 2 # Align it to the top of the screen

        buy_menu_sprite = Sprite(
            "client/assets/buy_menu.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )
        buy_menu_sprite.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen

        board_start_x = GAME_WIDTH / 2 - lawn_sprite.width / 2
        board_end_y = GAME_HEIGHT - lawn_sprite.height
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
        self.background.append(lawn_sprite)
        self.background.append(buy_menu_sprite)
    
    def draw_scene(self):
        self.background.draw(pixelated=True)
        for text in self.unit_shop_text:
            text.draw()
