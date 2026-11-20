import arcade
import threading
from websockets import ConnectionClosed
from websockets.sync.client import connect
from client.network import GameConnection
from client.scenes.connect import ConnectScene
from shared.network import Event, MessageEvent, DisconnectEvent
import shared.globals
from queue import Queue
from client.client_event import ClientEvent

class GameWindow(arcade.Window):
    def __init__(self):
        super().__init__(800, 600, title="Autobattler")
        self.conn: GameConnection | None = None

        self.username: str | None = None

        self.current_scene = ConnectScene()
        self.show_view(self.current_scene)

        self.client_events = Queue[ClientEvent]()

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

    def set_scene(self, scene):
        if self.current_scene is not None:
            del self.current_scene
        self.current_scene = scene
        self.show_view(self.current_scene)

    def attempt_reconnection(self):
        if self.conn is None:
            self.set_scene(ConnectScene())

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
