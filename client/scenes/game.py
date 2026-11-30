from arcade import Sprite, SpriteList

from client.client import GAME_HEIGHT, GAME_WIDTH
from client.scenes.scene import Scene


class GameScene(Scene):
    def _init_game(self):
        lawn_sprite = Sprite(
            "client/assets/board.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2
        )

        self.lawn = SpriteList()
        self.lawn.append(lawn_sprite)
    
    def draw_scene(self):
        self.lawn.draw()