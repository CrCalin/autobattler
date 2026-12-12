import asyncio
from websockets import ConnectionClosedError, ConnectionClosedOK
from websockets.asyncio.server import ServerConnection, serve
from server.client_info import ClientInfo
from server.client_states.connected import ConnectedState
from server.client_states.state_base import ClientStateBase
from server.network import GameConnection
from server.server_state import ServerState
from shared.validation import check_username
import shared.utils

_server_state = ServerState()

async def handle_client(ws: ServerConnection) -> None:
    conn = GameConnection(ws)
    client_info = ClientInfo(conn)
    client_state: ClientStateBase = ConnectedState()

    try:
        while True:
            event = await conn.receive()

            client_state = client_state.handle_server(client_info)
            client_state = await client_state.handle_network(event, client_info, _server_state, conn)

            if shared.utils.debug:
                print(event)
    except ConnectionClosedOK:
        print("Client disconnected normally")
    except ConnectionClosedError as exc:
        print(f"Client disconnected unexpectedly: {exc}")
    finally:
        if client_info.username is not None:
            await _server_state.remove_client(client_info)

        await conn.close()


async def _main(port: int) -> None:
    host = "localhost"

    async with serve(handle_client, host, port) as server:
        print(f"Server started on port {port}.")
        await server.serve_forever()

def run_server(port: int) -> None:
    asyncio.run(_main(port))

if __name__ == "__main__":
    run_server(8765)
