from msgspec import msgpack
from websockets.asyncio.server import ServerConnection
from shared.network import Event

class GameConnection:
    def __init__(self, ws: ServerConnection) -> None:
        self.ws = ws

        self.encoder = msgpack.Encoder()
        self.decoder: msgpack.Decoder[Event] = msgpack.Decoder(type=Event)

    async def receive(self) -> Event:
        return self.decoder.decode(await self.ws.recv(decode=False))

    async def send(self, event: Event) -> None:
        await self.ws.send(self.encoder.encode(event))

    async def close(self) -> None:
        await self.ws.close()
