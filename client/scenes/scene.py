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
    def _game(self) -> "GameWindow":
        return cast("GameWindow", self.window)

    @property
    def _camera(self) -> arcade.Camera2D:
        return self._game.camera

    def _init_ui(self) -> None:
        pass

    def _init_game(self) -> None:
        pass

    @final
    def on_draw_before_ui(self) -> None:
        with self._camera.activate():
            self._draw_scene()
    
    def _draw_scene(self) -> None:
        """
        Override this instead of on_draw_before_ui()
        """
        pass