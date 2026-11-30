from collections.abc import Sequence
from typing import TYPE_CHECKING

from shared.game.player_state import PlayerState, Resource
if TYPE_CHECKING:
    from .units.unit import Unit

from .board_state import BoardState
from .constants import BOARD_SIZE_X, BOARD_SIZE_Y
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
            if not self.buy_unit(player, Unit(cell, self)):
                return "Not enough gold"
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

    def buy_unit(self, player: PlayerState, unit: Unit) -> bool:
        if player.resources[Resource.GOLD] >= unit.COST:
            player.resources[Resource.GOLD] -= unit.COST
            player.units.append(unit)
            self._board.add_unit(unit)
            return True
        
        return False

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
    
    def tick(self):
        pass
