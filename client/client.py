import arcade
import threading
from websockets.sync.client import connect
from client.network import GameConnection
from client.scenes.connect import ConnectScene
from shared.network import Event, MessageEvent, DisconnectEvent
import shared.globals

class GameWindow(arcade.Window):
    def __init__(self):
        super().__init__(800, 600, title="Autobattler")
        self.conn: GameConnection | None = None

        self.current_scene = ConnectScene()
        self.show_view(self.current_scene)

    def _connect(self):
        threading.Thread(
            target=self._connection_handler,
            daemon=True,
        ).start()

    def _connection_handler(self):
        with connect("ws://localhost:8765") as ws:
            conn = GameConnection(ws)
            self.conn = conn

            try:
                conn.receive_all()
            finally:
                self.conn = None

    def set_scene(self, scene):
        assert self.current_scene is not None
        del self.current_scene
        self.current_scene = scene
        self.show_view(self.current_scene)

    def attempt_reconnection(self):
        if self.conn is None:
            self.set_scene(ConnectScene())

    def default_event_handler(self, event: Event):
        match event:
            case MessageEvent(message):
                if shared.globals.debug:
                    print(message)
            case DisconnectEvent():
                self.conn = None
                self.attempt_reconnection()
            case _:
                pass
