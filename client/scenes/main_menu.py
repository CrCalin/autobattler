from client.ui_helpers import tree_from_dict
from shared.network import JoinQueueEvent, LeaveQueueEvent, MatchMadeEvent

from .. import scenes # this looks insane but i think it's correct
import arcade.gui
from queue import Empty

class MainMenuScene(scenes.Scene):
    def _init_ui(self) -> None:
        anchor = arcade.gui.UIAnchorLayout()

        vbox = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=15
        )

        self._label = arcade.gui.UILabel(
            text="Hello, " + str(self._game.username) + "!",
            font_size=48
        )

        self._queue_button = arcade.gui.UIFlatButton(
            text="Queue",
            width=200,
            height=50
        )
        self._queue_button.push_handlers(on_click=self._on_queue_button_click)

        tree_from_dict({
            anchor: {
                vbox: {
                    self._label: None,
                    self._queue_button: None
                }
            }
        })

        self.ui.add(anchor)

    def _init_game(self) -> None:
        self._queueing = False

    def on_update(self, delta_time: float) -> None:
        while True:
            try:
                event = self._game.client_events.get_nowait()
            except Empty:
                break

            match event:
                case _:
                    self._game.default_client_event_handler(event)

        if self._game.conn is None:
            self._game.attempt_reconnection()
            return
        for event in self._game.conn.poll():
            match (event):
                case MatchMadeEvent():
                    self._game.set_scene(scenes.GameScene())
                case _:
                    self._game.default_network_event_handler(event)

    def _on_queue_button_click(self, _: arcade.gui.UIOnClickEvent) -> None:
        if not self._queueing:
            self._queueing = True

            if self._game.conn is None:
                self._game.attempt_reconnection()
                return
            self._game.conn.send(JoinQueueEvent())

            self._queue_button.text = "Leave queue"
            self._label.text = "Queued..."
        else:
            self._queueing = False

            if self._game.conn is None:
                self._game.attempt_reconnection()
                return
            self._game.conn.send(LeaveQueueEvent())

            self._queue_button.text = "Queue"
            self._label.text = "Left queue"
