import asyncio
from copy import deepcopy

from server.client_info import ClientInfo
from server.client_states.state_base import ClientStateBase, warn_unhandled_event
from server.network import GameConnection
from server.server_state import ServerState
from shared.game.game_state import GameState
from shared.network import Event, ReadyEvent, ReadyResultEvent, RoundOutcome, RoundResultEvent

class InMatchState(ClientStateBase):
    async def handle_network(self, event: Event, client_info: ClientInfo, server_state: ServerState, conn: GameConnection) -> ClientStateBase:
        if not isinstance(event, ReadyEvent):
            return await super().handle_network(event, client_info, server_state, conn)

        lobby = server_state.get_lobby(client_info)
        player_index = lobby.players.index(client_info)
        if event.round_number != lobby.round_number:
            raise RuntimeError(f"Received Ready for round {event.round_number}, expected {lobby.round_number}")
        if lobby.game_state.player(player_index).ready:
            warn_unhandled_event(event)
            return self

        # A rejected batch leaves the server at the preparation baseline for retry.
        candidate = deepcopy(lobby.game_state)
        failure = candidate.replay_player_actions(player_index, event.actions)
        if failure is not None:
            await conn.send(ReadyResultEvent(*failure, round_number=event.round_number))
            return self

        candidate.player(player_index).ready = True
        lobby.game_state = candidate
        if not candidate.player(1 - player_index).ready:
            await conn.send(ReadyResultEvent(round_number=event.round_number))
            return self

        winner, tick_hashes = await asyncio.to_thread(GameState.simulate_combat, candidate)
        lobby.round_number += 1
        for index in range(2):
            candidate.player(index).ready = False

        if winner is None:
            first_outcome = second_outcome = RoundOutcome.DRAW
        elif winner == 0:
            first_outcome, second_outcome = RoundOutcome.WIN, RoundOutcome.LOSS
        else:
            first_outcome, second_outcome = RoundOutcome.LOSS, RoundOutcome.WIN

        formations = (
            [unit.get_board_position() for unit in candidate.player(0).units],
            [unit.get_board_position() for unit in candidate.player(1).units],
        )
        first_resources = {resource.name: amount for resource, amount in candidate.player(0).resources.items()}
        second_resources = {resource.name: amount for resource, amount in candidate.player(1).resources.items()}
        first_player, second_player = lobby.players
        await asyncio.gather(
            first_player.conn.send(RoundResultEvent(event.round_number, first_outcome, formations, first_resources, 0, tick_hashes)),
            second_player.conn.send(RoundResultEvent(event.round_number, second_outcome, formations, second_resources, 1, tick_hashes)),
        )
        return self
