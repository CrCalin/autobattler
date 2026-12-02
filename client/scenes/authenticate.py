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

        self.username_input = SingleLineInput(
            width=250,
            height=40,
            font_size=24,
            multiline=False
        )
        self.username_input.on_submit = partial(self.attempt_login, None)

        self.button = UIFlatButton(
            text="Login",
            width=300,
            height=50
        )
        self.button.on_click = self.attempt_login
        self.button.disabled = True

        self.error_label = UILabel(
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
                        self.username_input: None
                    },
                    self.button: None,
                    self.error_label: None
                }
            }
        })

        self.ui.add(anchor)

    def on_show_view(self) -> None:
        super().on_show_view()
        self.username_input.activate()

    def attempt_login(self, event: UIOnClickEvent | None) -> None:
        print(f"Attempting to login with username: {self.username_input.text}")

        if (reason := check_username(self.username_input.text)) != "ok":
            self.error_label.text = "Invalid username: " + reason
            return

        if self.game.conn is None:
            self.game.attempt_reconnection()
            return

        self.game.conn.send(AuthenticateEvent(self.username_input.text))
        self.game.username = self.username_input.text

        self.button.disabled = True

    def on_key_press(self, symbol: int, modifiers: int) -> None: # TODO: REMOVE THIS IN FINAL BUILD
        if not debug:
            print("REMOVE THIS IN FINAL BUILD")
            return
        if symbol == arcade.key.SPACE:
            self.game.username = None
            self.game.set_scene(scenes.GameScene())

    def on_update(self, delta_time: float) -> None:
        if self.game.conn is None:
            self.game.attempt_reconnection()
            return

        for event in self.game.conn.poll():
            match event:
                case AuthenticateResponseEvent(response):
                    if response == AuthenticateResponseEvent.Response.OK:
                        # We're logged in!
                        self.game.set_scene(scenes.MainMenuScene())
                    else:
                        match response:
                            case AuthenticateResponseEvent.Response.USERNAME_IN_USE:
                                self.error_label.text = "Username already in use"
                            case AuthenticateResponseEvent.Response.INVALID_USERNAME:
                                self.error_label.text = "Invalid username"
                            case AuthenticateResponseEvent.Response.ALREADY_AUTHENTICATED:
                                self.error_label.text = "Already authenticated, try restarting game"
                        self.button.disabled = False
                        self.game.username = None
                case _:
                    self.game.default_network_event_handler(event)

        if len(self.username_input.text) < 4:
            self.button.disabled = True
        else:
            self.button.disabled = False
