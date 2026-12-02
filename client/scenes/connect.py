from .scene import Scene
from .authenticate import AuthenticateScene
import arcade.gui
from queue import Empty
from client.client_event import ClientEvent

class ConnectScene(Scene):
    def __init__(self) -> None:
        super().__init__()

        self.game.connect()

    def _init_ui(self) -> None:
        anchor = arcade.gui.UIAnchorLayout()

        self.label = arcade.gui.UILabel(
            text="Connecting...",
            font_size=48
        )

        anchor.add(self.label)

        self.ui.add(anchor)

    def on_update(self, delta_time: float) -> None:
        while True:
            try:
                event = self.game.client_events.get_nowait()
            except Empty:
                break

            match event:
                case ClientEvent.TIMED_OUT:
                    self.label.text = "Timed out, retrying..."
                    self.game.connect()
                case _:
                    self.game.default_client_event_handler(event)

        if self.game.conn is not None:
            self.game.set_scene(AuthenticateScene())
        