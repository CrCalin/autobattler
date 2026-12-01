from __future__ import annotations

from typing import TYPE_CHECKING

from .unit import Unit, UnitType

if TYPE_CHECKING:
    from ..game_state import GameState

class Fighter(Unit):
    unit_type = UnitType.FIGHTER
    COST = 10 # initial cost, in gold
    UPKEEP = 2 # per turn, in gold

    def __init__(self, position: tuple[int, int], game_state: GameState):
        self._move_speed = 10
        self._range = 1.5

        self._attack_speed = 5
        self._damage = 5

        self._max_health = 100
        self._defense = 0
        super().__init__(position, game_state)
