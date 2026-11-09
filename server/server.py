import asyncio
from websockets import ConnectionClosedError, ConnectionClosedOK
from websockets.asyncio.server import ServerConnection, serve
from server.network import GameConnection
from shared.network import AuthenticateEvent, AuthenticateResponseEvent, MessageEvent, DisconnectEvent
from shared.validation import check_username
import shared.globals

users: dict[str, GameConnection] = {}

async def handle_client(ws: ServerConnection) -> None:
    conn = GameConnection(ws)
    client_username: str | None = None # if not None, the client is considered authenticated

    try:
        while True:
            event = await conn.receive()

            match event:
                case AuthenticateEvent(username):
                    if client_username is not None:
                        await conn.send(AuthenticateResponseEvent(AuthenticateResponseEvent.Response.ALREADY_AUTHENTICATED))
                        continue

                    if check_username(username) != "ok":
                        await conn.send(AuthenticateResponseEvent(AuthenticateResponseEvent.Response.INVALID_USERNAME))
                        continue

                    if username in users:
                        await conn.send(AuthenticateResponseEvent(AuthenticateResponseEvent.Response.USERNAME_IN_USE))
                        continue

                    client_username = username
                    users[client_username] = conn

                    await conn.send(AuthenticateResponseEvent(AuthenticateResponseEvent.Response.OK))

                case MessageEvent(message):
                    if client_username is None:
                        continue

                    print(f"{client_username}: {message}")

                case DisconnectEvent():
                    break

                case _:
                    print(f"Unhandled event: {event}. A regular client should never send this.")

            if shared.globals.debug:
                print(event)
    except ConnectionClosedOK:
        print("Client disconnected normally")
    except ConnectionClosedError as exc:
        print(f"Client disconnected unexpectedly: {exc}")
    finally:
        if client_username is not None:
            users.pop(client_username)

        await conn.close()


async def main() -> None:
    host = "localhost"
    port = 8765

    async with serve(handle_client, host, port) as server:
        print(f"Server started on port {port}.")
        await server.serve_forever()

def run_server() -> None:
    asyncio.run(main())

if __name__ == "__main__":
    run_server()