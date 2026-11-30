import math
from nt import close

from ..constants import BOARD_SIZE_Y

from ..game_state import GameState

from .actions import UnitAction

class Unit:
    _board_position: tuple[int, int]
    def get_board_position(self) -> tuple[int, int]:
        return self._board_position
    
    _action: tuple[UnitAction, None | tuple[int, int] | Unit, int] = (UnitAction.IDLE, None, 0)
    """
    if action[0] == Action.IDLE, then action[1] is None\n
    if action[0] == Action.MOVING, then action[1] is tuple[int, int]\n
    if action[0] == Action.ATTACKING, then action[1] is Unit

    action[2] is the number of ticks remaining for the action to complete
    """
    COST = 0 # initial cost, in gold
    upkeep = 0 # per turn, in gold
    _target: Unit | None = None

    _move_speed = 10
    _range = 3

    _attack_speed = 5
    _damage = 5

    _health = 100
    _defense = 0

    _game_state: GameState
    def __init__(self, position: tuple[int, int], game_state: GameState):
        self._board_position = position
        self._game_state = game_state

    def tick(self):
        match self._action[0]:
            case UnitAction.IDLE:
                self.update_action()
            case UnitAction.MOVING:
                assert self._action[1] is tuple[int, int]
                if self._action[2] != 0:
                    self._action = (UnitAction.MOVING, self._action[1], self._action[2] - 1)
                else:
                    self._board_position = self._action[1]
                    self.update_action()
            case UnitAction.ATTACKING:
                assert self._action[1] is Unit
                if self._action[2] != 0:
                    self._action = (UnitAction.ATTACKING, self._action[1], self._action[2] - 1)
                else:
                    self._action[1].take_damage(self._damage)
                    self.update_action()

    def update_action(self):
        self._target = self.find_target()
        assert self._target is not None
        if not self.in_range(self._target):
            self._action = (UnitAction.MOVING, self.pathfind(), self._move_speed)
        else:
            self._action = (UnitAction.ATTACKING, self._target, self._attack_speed)

    def find_target(self) -> Unit | None:
        """
        Returns the closest enemy unit
        """
        enemies = self._game_state.enemy_of_unit(self).units
        closest : Unit | None = None
        closest_distance = float('inf')
        for unit in enemies:
            distance = self.distance_to(unit)
            if distance < closest_distance:
                closest = unit
                closest_distance = distance
            elif distance == closest_distance:
                assert closest is not None
                # choose the one closest to the middle of the board on the y axis
                dist1 = math.fabs(closest.get_board_position()[1] - (BOARD_SIZE_Y - 1) / 2)
                dist2 = math.fabs(unit.get_board_position()[1] - (BOARD_SIZE_Y - 1) / 2)
                if dist1 < dist2:
                    closest = unit
        return closest
        
    def distance_to(self, unit: Unit) -> float:
        x1, y1 = self._board_position
        x2, y2 = unit.get_board_position()
        # Euclidean distance
        return ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5

    def in_range(self, unit: Unit) -> bool:
        return self.distance_to(unit) <= self._range
    
    def pathfind(self) -> tuple[int, int]:
        """
        Returns a tuple of (x, y) coordinates, the next step in the path towards the target
        """
        # TODO: implement this for real 
        if self._board_position[1] > 0:
            return (self._board_position[0], self._board_position[1] - 1)
        else:
            return (self._board_position[0], self._board_position[1] + 1)
    
    def take_damage(self, damage: int):
        damage = max(damage - self._defense, 1)
        self._health -= damage
