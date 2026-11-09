from .scene import Scene
from .authenticate import AuthenticateScene
import arcade.gui

class ConnectScene(Scene):
    def __init__(self):
        super().__init__()

        anchor = arcade.gui.UIAnchorLayout()

        anchor.add(arcade.gui.UILabel(
            text="Connecting...",
            font_size=48
        ))

        self.game._connect()

    def on_update(self, delta_time: float):
        if self.game.conn is not None:
            self.game.set_scene(AuthenticateScene())