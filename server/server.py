import asyncio
from websockets.asyncio.server import ServerConnection, serve
from network import GameConnection


async def handle_client(ws: ServerConnection) -> None:
    conn = GameConnection(ws)

    try:
        while True:
            message = await conn.receive()

            if message["type"] == "disconnected":
                break

            print(message)

    finally:
        await conn.close()


async def main() -> None:
    async with serve(handle_client, "localhost", 8765) as server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())