from collections.abc import Sequence
from copy import deepcopy
from math import dist
from typing import TYPE_CHECKING

from shared.game.player_state import PlayerState, Resource
if TYPE_CHECKING:
    from .units.unit import Unit

from .board_state import BoardState
from .constants import BOARD_SIZE_X, BOARD_SIZE_Y, COMBAT_TICK_LIMIT
from .player_action import PlaceUnitAction, PreparationAction, SellUnitAction

class GameState:
    _board: BoardState
    _player1: PlayerState
    _player2: PlayerState

    def __init__(self):
        self._board = BoardState()
        self._player1 = PlayerState()
        self._player2 = PlayerState()

    @property
    def board(self) -> BoardState:
        return self._board

    def player(self, player_index: int) -> PlayerState:
        return (self._player1, self._player2)[player_index]

    def apply_player_action(self, player_index: int, action: PreparationAction) -> str | None:
        from .units.unit import Unit

        if not isinstance(action, (PlaceUnitAction, SellUnitAction)):
            return "Action unavailable"

        x, y = action.cell
        if not (0 <= x < BOARD_SIZE_X // 2 and 0 <= y < BOARD_SIZE_Y):
            return "Tile outside your territory"

        # Both clients view their own territory on the left.
        cell = (x if player_index == 0 else BOARD_SIZE_X - 1 - x, y)
        player = self.player(player_index)
        unit = self._board.unit_at(cell)
        if isinstance(action, PlaceUnitAction):
            if unit is not None:
                return "Tile is occupied"
            new_unit = Unit(cell, self)
            if not self.can_buy(player, new_unit):
                return "Not enough gold"
            player.resources[Resource.GOLD] -= new_unit.COST
            self.add_unit(player, new_unit)
        elif unit is None or not self.sell_unit(player, unit):
            return "No unit to sell"
        return None

    def replay_player_actions(
        self, player_index: int, actions: Sequence[PreparationAction],
    ) -> tuple[int, str] | None:
        for index, action in enumerate(actions):
            if (reason := self.apply_player_action(player_index, action)) is not None:
                return index, reason
        return None

    def add_unit(self, player: PlayerState, unit: Unit):
        player.units.append(unit)
        self._board.add_unit(unit)

    def can_buy(self, player: PlayerState, unit: Unit) -> bool:
        return player.resources[Resource.GOLD] >= unit.COST

    def sell_unit(self, player: PlayerState, unit: Unit) -> bool:
        if unit in player.units:
            player.units.remove(unit)
            self._board.remove_unit(unit)
            player.resources[Resource.GOLD] += unit.COST
            return True
        
        return False
    
    def enemy_of_unit(self, unit: Unit) -> PlayerState:
        if unit in self._player1.units:
            return self._player2
        elif unit in self._player2.units:
            return self._player1
        else:
            # This should be unreachable
            raise ValueError("Unit is not owned by any player")

    @staticmethod
    def simulate_combat(game_state: GameState, tick_limit: int = COMBAT_TICK_LIMIT) -> int | None:
        combat = deepcopy(game_state)
        for _ in range(tick_limit):
            if not combat._player1.units or not combat._player2.units:
                break
            combat.tick()

        if combat._player1.units and not combat._player2.units:
            return 0
        if combat._player2.units and not combat._player1.units:
            return 1
        return None
    
    def tick(self) -> list[tuple[Unit, Unit]]:
        """
        Returns a list of who attacked who
        """
        if not self._player1.units or not self._player2.units:
            return []

        moves: dict[tuple[int, int], list[Unit]] = {}
        attacks: list[tuple[Unit, Unit]] = []
        # All units read the same board and health before any actions resolve.
        for unit in (*self._player1.units, *self._player2.units):
            action = unit.tick()
            if isinstance(action, tuple):
                if action not in moves:
                    moves[action] = []
                moves[action].append(unit)
            elif action is not None:
                attacks.append((unit, action))

        center = ((BOARD_SIZE_X - 1) / 2, (BOARD_SIZE_Y - 1) / 2)

        def move_priority(unit: Unit) -> tuple[int, float]:
            # TODO: Compare unit levels after type and before distance once levels exist.
            return unit.unit_type, dist(unit.get_board_position(), center)

        completed: list[Unit] = []
        for destination, contenders in moves.items():
            contenders.sort(key=move_priority, reverse=True)
            unit = contenders[0]
            if len(contenders) > 1 and move_priority(unit) == move_priority(contenders[1]):
                continue
            unit.move_to(destination)
            completed.append(unit)

        # Apply each hit separately so armor and minimum damage apply per attack.
        for attacker, target in attacks:
            attacker.attack(target)
            completed.append(attacker)

        for player in (self._player1, self._player2):
            for unit in player.units.copy():
                if not unit.alive:
                    self._board.remove_unit(unit)
                    player.units.remove(unit)

        for unit in completed:
            if unit.alive:
                unit.update_action()
        return attacks
