from msgspec import msgpack
from websockets.asyncio.server import ServerConnection
from shared.network import Event

class GameConnection:
    def __init__(self, ws: ServerConnection) -> None:
        self._ws = ws

        self._encoder = msgpack.Encoder()
        self._decoder: msgpack.Decoder[Event] = msgpack.Decoder(type=Event)

    async def receive(self) -> Event:
        return self._decoder.decode(await self._ws.recv(decode=False))

    async def send(self, event: Event) -> None:
        await self._ws.send(self._encoder.encode(event))

    async def close(self) -> None:
        await self._ws.close()
