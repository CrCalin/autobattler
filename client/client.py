import arcade
import threading
from websockets import ConnectionClosed
from websockets.sync.client import connect
from client.constants import GAME_HEIGHT, GAME_WIDTH, WINDOW_HEIGHT, WINDOW_WIDTH
from client.network import GameConnection
from client import scenes
from shared.network import Event, MessageEvent, DisconnectEvent
import shared.globals
from queue import Queue
from client.client_event import ClientEvent


class GameWindow(arcade.Window):
    def __init__(self):
        super().__init__(WINDOW_WIDTH, WINDOW_HEIGHT, title="Autobattler", resizable=True, center_window=True, antialiasing=False)
        self.conn: GameConnection | None = None

        self.username: str | None = None

        self.camera = arcade.Camera2D(
            projection=arcade.LBWH(
                -GAME_WIDTH / 2,
                -GAME_HEIGHT / 2,
                GAME_WIDTH,
                GAME_HEIGHT,
            ),
            position=(
                GAME_WIDTH / 2,
                GAME_HEIGHT / 2,
            ),
        )

        self.camera.match_window(
            projection=False,
            aspect=GAME_WIDTH / GAME_HEIGHT,
        )

        self.show_view(scenes.ConnectScene())

        self.client_events = Queue[ClientEvent]()

        arcade.load_font("client/assets/Tiny5.ttf")

    def connect(self):
        threading.Thread(
            target=self._connection_handler,
            daemon=True,
        ).start()

    def _connection_handler(self):
        try:
            with connect("ws://localhost:8765") as ws:
                self.conn = GameConnection(ws)
                try:
                    self.conn.receive_all()
                finally:
                    self.conn = None
        except TimeoutError, ConnectionRefusedError:
            self.client_events.put(ClientEvent.TIMED_OUT)
        except ConnectionClosed:
            self.client_events.put(ClientEvent.DISCONNECTED)

    def set_scene(self, scene: scenes.Scene):
        self.show_view(scene)

    def attempt_reconnection(self):
        if self.conn is None:
            self.set_scene(scenes.ConnectScene())

    def default_network_event_handler(self, event: Event):
        match event:
            case MessageEvent(message):
                if shared.globals.debug:
                    print(message)
            case DisconnectEvent():
                self.conn = None
                self.attempt_reconnection()
            case _:
                pass

    def default_client_event_handler(self, event: ClientEvent):
        match event:
            case ClientEvent.DISCONNECTED:
                self.attempt_reconnection()
            case _:
                pass

    def on_resize(self, width, height):
        super().on_resize(width, height)
        self.camera.match_window(projection=False, aspect=GAME_WIDTH / GAME_HEIGHT)
