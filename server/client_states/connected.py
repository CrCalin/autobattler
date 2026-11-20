from server.client_info import ClientInfo
from server.client_states.state_base import ClientStateBase, warn_unhandled_event
from server.client_states.authenticated import AuthenticatedState
from server.network import GameConnection
from server.server_state import ServerState
from shared.network import Event, AuthenticateEvent, AuthenticateResponseEvent
from shared.validation import check_username

class ConnectedState(ClientStateBase):
    """
    Initial state of a client after connecting to the server.
    Allows the client to authenticate.
    """
    async def handle_network(self, event: Event, client_info: ClientInfo, server_state: ServerState, conn: GameConnection) -> ClientStateBase:
        match event:
            case AuthenticateEvent(username):
                if client_info.username is not None:
                    warn_unhandled_event(event)
                    return self

                if check_username(username) != "ok":
                    await conn.send(AuthenticateResponseEvent(AuthenticateResponseEvent.Response.INVALID_USERNAME))
                    return self

                if username in server_state.get_clients():
                    await conn.send(AuthenticateResponseEvent(AuthenticateResponseEvent.Response.USERNAME_IN_USE))
                    return self

                client_info.username = username
                server_state.add_client(client_info)

                await conn.send(AuthenticateResponseEvent(AuthenticateResponseEvent.Response.OK))
                return AuthenticatedState()
            case _:
                await super().handle_network(event, client_info, server_state, conn)
        
        return self
