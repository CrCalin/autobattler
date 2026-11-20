from server.client_info import ClientInfo
from server.client_states.state_base import ClientStateBase
from server.client_states.in_match import InMatchState
from server.network import GameConnection
from server.server_event import ServerEvent
from server.server_state import ServerState
from shared.network import Event, JoinQueueEvent, LeaveQueueEvent

class AuthenticatedState(ClientStateBase):
    def handle_server(self, client_info: ClientInfo) -> ClientStateBase:
        if client_info.server_event is not None:
            match client_info.server_event:
                case ServerEvent.MATCH_MADE:
                    client_info.server_event = None
                    return InMatchState()
                case _:
                    return super().handle_server(client_info)
        return self

    """
    Client is now authenticated and can queue to matchmaking.
    """
    async def handle_network(self, event: Event, client_info: ClientInfo, server_state: ServerState, conn: GameConnection) -> ClientStateBase:
        assert client_info.username is not None # keeping the type checker happy
        
        match event:
            case JoinQueueEvent():
                await server_state.add_to_matchmaking_queue(client_info.username)
            case LeaveQueueEvent():
                server_state.remove_from_matchmaking_queue(client_info.username)
            case _:
                await super().handle_network(event, client_info, server_state, conn)
        
        return self