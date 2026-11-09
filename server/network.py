import json
from websockets.asyncio.server import ServerConnection
from game.network import Message

class GameConnection:
    def __init__(self, ws: ServerConnection):
        self.ws = ws

    async def receive(self) -> Message:
        return json.loads(await self.ws.recv())

    async def send(self, message: Message) -> None:
        await self.ws.send(json.dumps(message))

    async def close(self) -> None:
        await self.ws.close()
