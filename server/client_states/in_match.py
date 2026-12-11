import asyncio
from copy import deepcopy

from server.client_info import ClientInfo
from server.client_states.state_base import ClientStateBase, warn_unhandled_event
from server.network import GameConnection
from server.server_event import ServerEvent
from server.server_state import Lobby, ServerState
from shared.game.game_state import CombatResult, GameState
from shared.game.player_state import PlayerState
from shared.network import DismissedUnits, Event, FormationUnit, FormationBuilding, ReadyEvent, ReadyResultEvent, RoundOutcome, RoundResultEvent

# The locked formations in server player order.
type UnitFormations = tuple[list[FormationUnit], list[FormationUnit]]
# The buildings in server player order.
type BuildingFormations = tuple[dict[int, FormationBuilding], dict[int, FormationBuilding]]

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

        await self._play_round(lobby, server_state, event.round_number)
        return self

    async def _play_round(self, lobby: Lobby, server_state: ServerState, round_number: int) -> None:
        state = lobby.game_state
        combat = await asyncio.to_thread(GameState.simulate_combat, state)
        formations = (self._capture_formation(state.player(0)), self._capture_formation(state.player(1)))
        buildings = (self._capture_buildings(state.player(0)), self._capture_buildings(state.player(1)))
        if combat.winner is not None:
            loser = state.player(1 - combat.winner)
            loser.castle_health = max(0, loser.castle_health - combat.castle_damage)

        dismissed = self._finish_match_or_open_preparation(lobby, server_state)
        await self._send_round_results(lobby, round_number, combat, formations, buildings, dismissed)

    @staticmethod
    def _capture_formation(player: PlayerState) -> list[FormationUnit]:
        return [
            FormationUnit(unit.get_board_tile(), unit.unit_type, tuple(unit.upgrades))
            for unit in player.units
        ]

    @staticmethod
    def _capture_buildings(player: PlayerState) -> dict[int, FormationBuilding]:
        return {
            slot: FormationBuilding(building.KIND, tuple(building.upgrades))
            for slot, building in player.buildings.items()
        }

    @staticmethod
    def _finish_match_or_open_preparation(lobby: Lobby, server_state: ServerState) -> DismissedUnits:
        """Return the dismissed tiles for each player in server player order."""
        state = lobby.game_state
        dismissed: DismissedUnits = ([], [])
        if state.player(0).castle_health == 0 or state.player(1).castle_health == 0:
            server_state.finish_match(lobby)
            return dismissed
        lobby.round_number += 1
        for index in range(2):
            player = state.player(index)
            dismissed[index].extend(state.settle_round_economy(player))
            player.ready = False
        return dismissed

    async def _send_round_results(
        self, lobby: Lobby, round_number: int, combat: CombatResult, formations: UnitFormations,
        buildings: BuildingFormations, dismissed: DismissedUnits,
    ) -> None:
        state = lobby.game_state
        first_result = self._make_round_result(state, round_number, combat, formations, buildings, dismissed, player_index=0)
        second_result = self._make_round_result(state, round_number, combat, formations, buildings, dismissed, player_index=1)
        first_player, second_player = lobby.players
        await asyncio.gather(first_player.conn.send(first_result), second_player.conn.send(second_result))

    @staticmethod
    def _make_round_result(
        state: GameState, round_number: int, combat: CombatResult, formations: UnitFormations,
        buildings: BuildingFormations, dismissed_units: DismissedUnits, player_index: int,
    ) -> RoundResultEvent:
        if combat.winner is None:
            outcome = RoundOutcome.DRAW
        elif combat.winner == player_index:
            outcome = RoundOutcome.WIN
        else:
            outcome = RoundOutcome.LOSS

        player = state.player(player_index)
        enemy = state.player(1 - player_index)
        resources = {resource.name: amount for resource, amount in player.resources.items()}
        return RoundResultEvent(
            round_number, outcome, formations, resources, buildings, player_index, combat.tick_hashes,
            castle_damage=combat.castle_damage,
            castle_health=player.castle_health,
            enemy_castle_health=enemy.castle_health,
            dismissed_units=dismissed_units,
        )
