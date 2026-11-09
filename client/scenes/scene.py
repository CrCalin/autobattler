import arcade.gui
from typing import cast, TYPE_CHECKING

if TYPE_CHECKING:
    from client.client import GameWindow

class Scene(arcade.gui.UIView):
    @property
    def game(self) -> "GameWindow":
        return cast("GameWindow", self.window)