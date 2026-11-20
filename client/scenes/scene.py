import arcade.gui
from typing import cast, TYPE_CHECKING

if TYPE_CHECKING:
    from client.client import GameWindow

class Scene(arcade.gui.UIView):
    def __init__(self):
        super().__init__()
        self._init_ui()

    @property
    def game(self) -> "GameWindow":
        return cast("GameWindow", self.window)

    def _init_ui(self):
        pass