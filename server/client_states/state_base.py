from server.client_info import ClientInfo
from server.network import GameConnection
from server.server_state import ServerState
from shared.network import Event, AuthenticateEvent, AuthenticateResponseEvent, MessageEvent, DisconnectEvent

class ClientStateBase:
    def handle_server(self, client_info: ClientInfo) -> ClientStateBase:
        """
        Template:
        ```python
        if client_info.server_event is not None:
            ...
            client_info.server_event = None
        return self
        ```
        """
        client_info.server_event = None
        return self

    async def handle_network(self, event: Event, client_info: ClientInfo, server_state: ServerState, conn: GameConnection) -> ClientStateBase:
        match event:
            case AuthenticateEvent(_):
                if client_info.username is not None:
                    await conn.send(AuthenticateResponseEvent(AuthenticateResponseEvent.Response.ALREADY_AUTHENTICATED))
                else:
                    warn_unhandled_event(event)
            case MessageEvent(message):
                if client_info.username is not None:
                    print(f"Received message from {client_info.username}: {message}")
            case DisconnectEvent():
                server_state.remove_client(client_info)
            case _:
                warn_unhandled_event(event)

        return self


def warn_unhandled_event(event: Event) -> None:
    print(f"Unhandled event: {event}. A regular client should never send this event in this context.")