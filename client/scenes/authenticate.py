from queue import Empty

import arcade.color
import arcade.key
from arcade.gui import UIAnchorLayout, UIBoxLayout, UIFlatButton, UILabel, UIOnClickEvent

from client import scenes
from client.gui.single_line_input import SingleLineInput
from client.ui_helpers import tree_from_dict
from shared.network import AuthenticateEvent, AuthenticateResponseEvent
from shared.utils import debug
from shared.validation import USERNAME_MIN_LENGTH, check_username

Response = AuthenticateResponseEvent.Response


class AuthenticateScene(scenes.Scene):
    # Setup

    def _init_game(self) -> None:
        self._pending_username: str | None = None

    def _init_ui(self) -> None:
        anchor = UIAnchorLayout()
        vbox = UIBoxLayout(vertical=True, space_between=15)
        title = UILabel(text="Authenticate", font_size=48)

        row = UIBoxLayout(vertical=False, space_between=10)
        username_label = UILabel(text="Username:", font_size=36)
        self._username_input = SingleLineInput(width=250, height=40, font_size=24, multiline=False)
        self._username_input.on_submit = self._attempt_login

        self._button = UIFlatButton(text="Login", width=300, height=50)
        self._button.push_handlers(on_click=self._on_login_click)
        self._button.disabled = True

        self._error_label = UILabel(text="", font_size=18, text_color=arcade.color.RED)

        tree_from_dict({
            anchor: {
                vbox: {
                    title: None,
                    row: {
                        username_label: None,
                        self._username_input: None,
                    },
                    self._button: None,
                    self._error_label: None,
                }
            }
        })
        self.ui.add(anchor)

    def on_show_view(self) -> None:
        super().on_show_view()
        self._username_input.activate()

    # Logging in

    def _on_login_click(self, _: UIOnClickEvent) -> None:
        self._attempt_login()

    def _attempt_login(self) -> None:
        if self._pending_username is not None:
            return  # already waiting for the server

        username = self._username_input.text
        if (reason := check_username(username)) != "ok":
            self._error_label.text = f"Invalid username: {reason}"
            return

        if self._game.conn is None:
            self._game.attempt_reconnection()
            return

        self._game.conn.send(AuthenticateEvent(username))
        self._pending_username = username
        self._error_label.text = ""

    def _handle_response(self, response: Response) -> None:
        if response == Response.OK:
            self._game.username = self._pending_username
            self._game.set_scene(scenes.MainMenuScene())
            return

        match response:
            case Response.USERNAME_IN_USE:
                self._error_label.text = "Username already in use"
            case Response.INVALID_USERNAME:
                self._error_label.text = "Invalid username"
            case Response.ALREADY_AUTHENTICATED:
                self._error_label.text = "Already authenticated, try restarting game"
        self._pending_username = None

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
                case AuthenticateResponseEvent(response):
                    self._handle_response(response)
                case _:
                    self._game.default_network_event_handler(event)

        # Only clickable once the name is long enough, and not while we wait for the server.
        too_short = len(self._username_input.text) < USERNAME_MIN_LENGTH
        self._button.disabled = too_short or self._pending_username is not None

    # Debug

    def on_key_press(self, symbol: int, modifiers: int) -> None: # TODO: REMOVE THIS IN FINAL BUILD
        if debug and symbol == arcade.key.SPACE and not self._username_input.text:
            self._game.username = None
            self._game.set_scene(scenes.GameScene())
