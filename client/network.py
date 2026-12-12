from collections.abc import Iterator

from msgspec import msgpack
from queue import Queue, Empty
from websockets import ConnectionClosedError, ConnectionClosedOK
from websockets.sync.client import ClientConnection
from shared.network import Event, DisconnectEvent, RoundResultEvent
import shared.utils

class GameConnection:
    def __init__(self, ws: ClientConnection) -> None:
        self._ws = ws
        self._inbox: Queue[Event] = Queue()

        self._encoder = msgpack.Encoder()
        self._decoder: msgpack.Decoder[Event] = msgpack.Decoder(type=Event)

    def receive_all(self) -> None:
        try:
            for message in self._ws:
                if not isinstance(message, bytes):
                    print("Received non-bytes message")
                    continue
                event = self._decoder.decode(message)
                self._inbox.put_nowait(event)
                if shared.utils.debug:
                    if isinstance(event, RoundResultEvent):
                        print(f"Received round {event.round_number} result with {len(event.tick_hashes)} tick hashes")
                    else:
                        print(f"Received: {event}")
        finally:
            self._inbox.put_nowait(DisconnectEvent())

    def send(self, event: Event) -> None:
        self._ws.send(self._encoder.encode(event))

    def poll(self) -> Iterator[Event]:
        """Take the received events one by one. If the caller stops early, the rest stay for the next poll."""
        while True:
            try:
                event = self._inbox.get_nowait()
            except Empty:
                return
            yield event

    def close(self) -> None:
        self._ws.close()
