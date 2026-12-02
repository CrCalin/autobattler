from collections.abc import Sequence
from copy import deepcopy

from shared.game.building import BUILDING_TYPES
from shared.game.constants import BOARD_SIZE_X
from shared.game.game_state import GameState
from shared.game.player_action import ActionRejection, PreparationAction
from shared.game.player_state import PlayerState, Resource
from shared.game.units import UNIT_TYPES
from shared.network import RoundResultEvent


class Preparation:
    def __init__(self) -> None:
        self._start = GameState()
        self._state = deepcopy(self._start)
        self._actions: list[PreparationAction] = []

    @property
    def state(self) -> GameState:
        return self._state

    @property
    def player(self) -> PlayerState:
        return self._state.player(0)

    @property
    def actions(self) -> Sequence[PreparationAction]:
        return self._actions

    def record(self, action: PreparationAction) -> ActionRejection | None:
        reason = self._state.apply_player_action(0, action)
        if reason is None:
            self._actions.append(action)
        return reason

    def undo(self) -> bool:
        if not self._actions:
            return False
        self.restore_action_prefix(len(self._actions) - 1)
        return True

    def restore_action_prefix(self, count: int) -> None:
        del self._actions[count:]
        self._state = deepcopy(self._start)
        failure = self._state.replay_player_actions(0, self._actions)
        if failure is not None:
            del self._actions[failure[0]:]

    def begin_round(self, result: RoundResultEvent) -> None:
        self._restore_round_state(result)
        self._start = deepcopy(self._state)
        self._actions.clear()

    def _restore_round_state(self, result: RoundResultEvent) -> None:
        self._state = GameState()
        player = self._state.player(0)
        enemy = self._state.player(1)

        player.castle_health = result.castle_health
        enemy.castle_health = result.enemy_castle_health
        player.buildings = {slot: BUILDING_TYPES[kind]() for slot, kind in result.buildings[result.player_index].items()}
        enemy.buildings = {slot: BUILDING_TYPES[kind]() for slot, kind in result.buildings[1 - result.player_index].items()}

        for resource, amount in result.resources.items():
            player.resources[Resource[resource]] = amount
        self._restore_formation(player, result.player_index, result)
        self._restore_formation(enemy, 1 - result.player_index, result)

    def _restore_formation(self, player: PlayerState, server_index: int, result: RoundResultEvent) -> None:
        for entry in result.formations[server_index]:
            if entry.cell in result.dismissed_units[server_index]:
                continue
            x, y = entry.cell
            if result.player_index == 1:
                x = BOARD_SIZE_X - 1 - x
            unit = UNIT_TYPES[entry.unit_type]((x, y), self._state)
            unit.apply_upgrades(entry.upgrades)
            self._state.add_unit(player, unit)
