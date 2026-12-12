from queue import Empty

from arcade.gui import UIAnchorLayout, UIBoxLayout, UIFlatButton, UILabel, UIOnClickEvent

from client import scenes
from client.ui_helpers import tree_from_dict
from shared.network import JoinQueueEvent, LeaveQueueEvent, MatchMadeEvent


class MainMenuScene(scenes.Scene):
    # Setup

    def _init_game(self) -> None:
        self._queueing = False

    def _init_ui(self) -> None:
        anchor = UIAnchorLayout()
        vbox = UIBoxLayout(vertical=True, space_between=15)
        self._label = UILabel(text=f"Hello, {self._game.username}!", font_size=48)
        self._queue_button = UIFlatButton(text="Queue", width=200, height=50)
        self._queue_button.push_handlers(on_click=self._on_queue_button_click)

        tree_from_dict({
            anchor: {
                vbox: {
                    self._label: None,
                    self._queue_button: None,
                }
            }
        })
        self.ui.add(anchor)

    # Matchmaking queue

    def _on_queue_button_click(self, _: UIOnClickEvent) -> None:
        """Join the queue, or leave it if we're already in it."""
        if self._game.conn is None:
            self._game.attempt_reconnection()
            return

        self._queueing = not self._queueing
        if self._queueing:
            self._game.conn.send(JoinQueueEvent())
            self._queue_button.text = "Leave queue"
            self._label.text = "Queued..."
        else:
            self._game.conn.send(LeaveQueueEvent())
            self._queue_button.text = "Queue"
            self._label.text = "Left queue"

    # Updates

    def on_update(self, delta_time: float) -> None:
        while True:
            try:
                client_event = self._game.client_events.get_nowait()
            except Empty:
                break
            self._game.default_client_event_handler(client_event)

        if self._game.conn is None:
            self._game.attempt_reconnection()
            return
        for event in self._game.conn.poll():
            match event:
                case MatchMadeEvent():
                    self._game.set_scene(scenes.GameScene())
                    return  # any events left are for the game scene
                case _:
                    self._game.default_network_event_handler(event)
