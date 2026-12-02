import asyncio
from copy import deepcopy

from server.client_info import ClientInfo
from server.client_states.state_base import ClientStateBase, warn_unhandled_event
from server.network import GameConnection
from server.server_event import ServerEvent
from server.server_state import ServerState
from shared.game.game_state import GameState
from shared.network import Event, FormationUnit, ReadyEvent, ReadyResultEvent, RoundOutcome, RoundResultEvent

class InMatchState(ClientStateBase):
    def handle_server(self, client_info: ClientInfo) -> ClientStateBase:
        if client_info.server_event == ServerEvent.MATCH_ENDED:
            from server.client_states.authenticated import AuthenticatedState

            client_info.server_event = None
            return AuthenticatedState()
        return super().handle_server(client_info)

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

        combat = await asyncio.to_thread(GameState.simulate_combat, candidate)
        formations = (
            [FormationUnit(unit.get_board_position(), unit.unit_type, tuple(unit.upgrades)) for unit in candidate.player(0).units],
            [FormationUnit(unit.get_board_position(), unit.unit_type, tuple(unit.upgrades)) for unit in candidate.player(1).units],
        )
        winner = combat.winner
        if winner is not None:
            loser = candidate.player(1 - winner)
            loser.castle_health = max(0, loser.castle_health - combat.castle_damage)
        dismissed: list[list[tuple[int, int]]] = [[], []]
        if candidate.player(0).castle_health == 0 or candidate.player(1).castle_health == 0:
            server_state.finish_match(lobby)
        else:
            lobby.round_number += 1
            for index in range(2):
                player = candidate.player(index)
                dismissed[index] = candidate.settle_round_economy(player)
                player.ready = False

        if winner is None:
            first_outcome = second_outcome = RoundOutcome.DRAW
        elif winner == 0:
            first_outcome, second_outcome = RoundOutcome.WIN, RoundOutcome.LOSS
        else:
            first_outcome, second_outcome = RoundOutcome.LOSS, RoundOutcome.WIN

        first_resources = {resource.name: amount for resource, amount in candidate.player(0).resources.items()}
        second_resources = {resource.name: amount for resource, amount in candidate.player(1).resources.items()}
        buildings = (candidate.player(0).building_kinds, candidate.player(1).building_kinds)
        first_player, second_player = lobby.players
        await asyncio.gather(
            first_player.conn.send(RoundResultEvent(
                event.round_number, first_outcome, formations, first_resources, buildings, 0, combat.tick_hashes,
                castle_damage=combat.castle_damage,
                castle_health=candidate.player(0).castle_health,
                enemy_castle_health=candidate.player(1).castle_health,
                dismissed_units=dismissed[0],
            )),
            second_player.conn.send(RoundResultEvent(
                event.round_number, second_outcome, formations, second_resources, buildings, 1, combat.tick_hashes,
                castle_damage=combat.castle_damage,
                castle_health=candidate.player(1).castle_health,
                enemy_castle_health=candidate.player(0).castle_health,
                dismissed_units=dismissed[1],
            )),
        )
        return self
