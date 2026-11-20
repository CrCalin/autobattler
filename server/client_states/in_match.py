from server.client_info import ClientInfo
from server.client_states.state_base import ClientStateBase
from server.network import GameConnection
from server.server_state import ServerState
from shared.network import Event

class InMatchState(ClientStateBase):
    async def handle_network(self, event: Event, client_info: ClientInfo, server_state: ServerState, conn: GameConnection) -> ClientStateBase:
        return await super().handle_network(event, client_info, server_state, conn)