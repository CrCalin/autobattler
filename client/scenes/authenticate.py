from functools import partial

from arcade.gui import UIAnchorLayout, UIBoxLayout, UIFlatButton, UILabel, UIInputText, UIOnClickEvent
import arcade.color

from client.gui.single_line_input import SingleLineInput
from client import scenes
from shared.utils import debug
from shared.network import AuthenticateEvent, AuthenticateResponseEvent
from shared.validation import check_username
from client.ui_helpers import tree_from_dict

class AuthenticateScene(scenes.Scene):
    def _init_ui(self) -> None:
        anchor = UIAnchorLayout()
        
        vbox = UIBoxLayout(
            vertical=True,
            space_between=15
        )

        authenticate_label = UILabel(
            text="Authenticate",
            font_size=48
        )

        row = UIBoxLayout(
            vertical=False,
            space_between=10
        )

        username_label = UILabel(
            text="Username:",
            font_size=36
        )

        self._username_input = SingleLineInput(
            width=250,
            height=40,
            font_size=24,
            multiline=False
        )
        self._username_input.on_submit = partial(self._attempt_login, None)

        self._button = UIFlatButton(
            text="Login",
            width=300,
            height=50
        )
        self._button.on_click = self._attempt_login
        self._button.disabled = True

        self._error_label = UILabel(
            text="",
            font_size=18,
            text_color=arcade.color.RED
        )

        tree_from_dict({
            anchor: {
                vbox: {
                    authenticate_label: None,
                    row: {
                        username_label: None,
                        self._username_input: None
                    },
                    self._button: None,
                    self._error_label: None
                }
            }
        })

        self.ui.add(anchor)

    def on_show_view(self) -> None:
        super().on_show_view()
        self._username_input.activate()

    def _attempt_login(self, event: UIOnClickEvent | None) -> None:
        print(f"Attempting to login with username: {self._username_input.text}")

        if (reason := check_username(self._username_input.text)) != "ok":
            self._error_label.text = "Invalid username: " + reason
            return

        if self._game.conn is None:
            self._game.attempt_reconnection()
            return

        self._game.conn.send(AuthenticateEvent(self._username_input.text))
        self._game.username = self._username_input.text

        self._button.disabled = True

    def on_key_press(self, symbol: int, modifiers: int) -> None: # TODO: REMOVE THIS IN FINAL BUILD
        if not debug:
            print("REMOVE THIS IN FINAL BUILD")
            return
        if symbol == arcade.key.SPACE:
            self._game.username = None
            self._game.set_scene(scenes.GameScene())

    def on_update(self, delta_time: float) -> None:
        if self._game.conn is None:
            self._game.attempt_reconnection()
            return

        for event in self._game.conn.poll():
            match event:
                case AuthenticateResponseEvent(response):
                    if response == AuthenticateResponseEvent.Response.OK:
                        # We're logged in!
                        self._game.set_scene(scenes.MainMenuScene())
                    else:
                        match response:
                            case AuthenticateResponseEvent.Response.USERNAME_IN_USE:
                                self._error_label.text = "Username already in use"
                            case AuthenticateResponseEvent.Response.INVALID_USERNAME:
                                self._error_label.text = "Invalid username"
                            case AuthenticateResponseEvent.Response.ALREADY_AUTHENTICATED:
                                self._error_label.text = "Already authenticated, try restarting game"
                        self._button.disabled = False
                        self._game.username = None
                case _:
                    self._game.default_network_event_handler(event)

        if len(self._username_input.text) < 4:
            self._button.disabled = True
        else:
            self._button.disabled = False
