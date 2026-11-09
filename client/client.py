import arcade
import threading
from websockets.sync.client import connect
from network import GameConnection


class Game(arcade.Window):
    def __init__(self):
        super().__init__(800, 600)
        self.conn: GameConnection | None = None

        threading.Thread(
            target=self._connect,
            daemon=True,
        ).start()

    def _connect(self):
        with connect("ws://localhost:8765") as ws:
            conn = GameConnection(ws)
            self.conn = conn

            try:
                conn.receive_all()
            finally:
                self.conn = None

    def on_update(self, delta_time: float):
        if self.conn:
            for message in self.conn.poll():
                print(message)