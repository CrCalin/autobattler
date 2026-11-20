from msgspec import msgpack
from queue import Queue, Empty
from websockets import ConnectionClosedError, ConnectionClosedOK
from websockets.sync.client import ClientConnection
from shared.network import Event, DisconnectEvent
import shared.globals

class GameConnection:
    def __init__(self, ws: ClientConnection) -> None:
        self.ws = ws
        self.inbox: Queue[Event] = Queue()

        self.encoder = msgpack.Encoder()
        self.decoder = msgpack.Decoder(type=Event)

    def receive_all(self) -> None:
        try:
            for message in self.ws:
                if not isinstance(message, bytes):
                    print("Received non-bytes message")
                    continue
                self.inbox.put_nowait(self.decoder.decode(message))
                if shared.globals.debug:
                    print(f"Received: {self.decoder.decode(message)}")
        finally:
            self.inbox.put_nowait(DisconnectEvent())

    def send(self, event: Event) -> None:
        self.ws.send(self.encoder.encode(event))

    def poll(self) -> list[Event]:
        events: list[Event] = []

        while True:
            try:
                events.append(self.inbox.get_nowait())
            except Empty:
                return events

    def close(self) -> None:
        self.ws.close()