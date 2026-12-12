from msgspec import msgpack
from websockets import ConnectionClosed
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
        try:
            await self._ws.send(self._encoder.encode(event))
        except ConnectionClosed:
            # This client left. Their own receive() ends their connection, so don't crash
            # here: we might be sending this from the other player's handler.
            pass

    async def close(self) -> None:
        await self._ws.close()
