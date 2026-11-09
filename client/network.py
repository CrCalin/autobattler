import json
from queue import Queue, Empty
from websockets.sync.client import ClientConnection
from game.network import Message


class GameConnection:
    def __init__(self, ws: ClientConnection) -> None:
        self.ws = ws
        self.inbox: Queue[Message] = Queue()

    def receive_all(self) -> None:
        try:
            for message in self.ws:
                self.inbox.put_nowait(json.loads(message))
        finally:
            self.inbox.put_nowait({"type": "disconnected"})

    def send(self, message: Message) -> None:
        self.ws.send(json.dumps(message))

    def poll(self) -> list[Message]:
        messages: list[Message] = []

        while True:
            try:
                messages.append(self.inbox.get_nowait())
            except Empty:
                return messages

    def close(self) -> None:
        self.ws.close()