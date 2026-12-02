import arcade.gui
from typing import cast, TYPE_CHECKING, final

if TYPE_CHECKING:
    from client.client import GameWindow

class Scene(arcade.gui.UIView):
    def __init__(self) -> None:
        super().__init__()
        self._init_ui()
        self._init_game()

    @property
    def game(self) -> "GameWindow":
        return cast("GameWindow", self.window)

    @property
    def camera(self) -> arcade.Camera2D:
        return self.game.camera

    def _init_ui(self) -> None:
        pass

    def _init_game(self) -> None:
        pass

    @final
    def on_draw_before_ui(self) -> None:
        with self.camera.activate():
            self.draw_scene()
    
    def draw_scene(self) -> None:
        """
        Override this instead of on_draw_before_ui()
        """
        pass