import arcade.gui
from .scene import Scene
from .main_menu import MainMenuScene
from shared.network import AuthenticateEvent, AuthenticateResponseEvent
from shared.validation import check_username

class AuthenticateScene(Scene):
    def __init__(self):
        super().__init__()

        self._init_ui()

    def _init_ui(self):
        anchor = arcade.gui.UIAnchorLayout()
        
        vbox = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=15
        )

        vbox.add(arcade.gui.UILabel(
            text="Authenticate",
            font_size=48
        ))

        row = arcade.gui.UIBoxLayout(
            vertical=False,
            space_between=10
        )

        row.add(arcade.gui.UILabel(
            text="Username:",
            font_size=18
        ))

        self.username_input = arcade.gui.UIInputText(
            width=250,
            height=40,
            font_size=24
        )

        row.add(self.username_input)

        vbox.add(row)

        self.button = arcade.gui.UIFlatButton(
            text="Login",
            width=300,
            height=50
        )

        self.button.push_handlers(on_click=self.attempt_login)

        vbox.add(self.button)

        self.error_label = arcade.gui.UILabel(
            text="",
            font_size=18,
            text_color=arcade.color.RED
        )

        vbox.add(self.error_label)

        anchor.add(
            child=vbox,
            anchor_x="center_x",
            anchor_y="center_y"
        )

        self.ui.add(anchor)

    def attempt_login(self, _):
        print(f"Attempting to login with username: {self.username_input.text}")

        if (reason := check_username(self.username_input.text)) != "ok":
            self.error_label.text = "Invalid username: " + reason
            return

        if self.game.conn is None:
            self.game.attempt_reconnection()
            return

        self.game.conn.send(AuthenticateEvent(self.username_input.text))

        self.button.disabled = True

    def on_update(self, delta_time: float):
        if self.game.conn is None:
            self.game.attempt_reconnection()
            return

        for event in self.game.conn.poll():
            match event:
                case AuthenticateResponseEvent(response):
                    if response == AuthenticateResponseEvent.Response.OK:
                        # We're logged in!
                        self.game.set_scene(MainMenuScene())
                    else:
                        match response:
                            case AuthenticateResponseEvent.Response.USERNAME_IN_USE:
                                self.error_label.text = "Username already in use"
                            case AuthenticateResponseEvent.Response.INVALID_USERNAME:
                                self.error_label.text = "Invalid username"
                            case AuthenticateResponseEvent.Response.ALREADY_AUTHENTICATED:
                                self.error_label.text = "Already authenticated, try restarting game"
                        self.button.disabled = False
                case _:
                    self.game.default_event_handler(event)


