from typing import TYPE_CHECKING

from shared.game.player_state import PlayerState, Resource
if TYPE_CHECKING:
    from .units.unit import Unit

from .board_state import BoardState

class GameState:
    _board: BoardState
    _player1: PlayerState
    _player2: PlayerState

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