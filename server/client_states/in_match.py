from copy import deepcopy

from server.client_info import ClientInfo
from server.client_states.state_base import ClientStateBase, warn_unhandled_event
from server.network import GameConnection
from server.server_state import ServerState
from shared.network import Event, ReadyEvent, ReadyResultEvent

class InMatchState(ClientStateBase):
    async def handle_network(self, event: Event, client_info: ClientInfo, server_state: ServerState, conn: GameConnection) -> ClientStateBase:
        if not isinstance(event, ReadyEvent):
            return await super().handle_network(event, client_info, server_state, conn)

        lobby = server_state.get_lobby(client_info)
        player_index = lobby.players.index(client_info)
        if lobby.game_state.player(player_index).ready:
            warn_unhandled_event(event)
            return self

        # A rejected batch leaves the server at the preparation baseline for retry.
        candidate = deepcopy(lobby.game_state)
        failure = candidate.replay_player_actions(player_index, event.actions)
        if failure is not None:
            await conn.send(ReadyResultEvent(*failure))
            return self

        candidate.player(player_index).ready = True
        lobby.game_state = candidate
        await conn.send(ReadyResultEvent())
        return self
