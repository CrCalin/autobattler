from functools import partial
import math
from collections import deque
from collections.abc import Sequence
from enum import IntEnum
from nt import close
from typing import ClassVar, TYPE_CHECKING

from ..constants import BOARD_SIZE_X, BOARD_SIZE_Y, COMBAT_TICKS_PER_SECOND
from ..upgrade import Upgrade, UpgradeId

if TYPE_CHECKING:
    from ..game_state import GameState

from .actions import UnitAction

class UnitType(IntEnum):
    RANGER = 0
    MAGE = 1
    FIGHTER = 2
    TANK = 3

class Unit:
    unit_type: ClassVar[UnitType]
    _board_position: tuple[int, int]
    def get_board_position(self) -> tuple[int, int]:
        return self._board_position

    def get_movement(self) -> tuple[tuple[int, int], int, int] | None:
        """
        Return (destination tile, ticks remaining, initial move timer) while moving.
        Relies on the unit's move speed not changing during the move.
        """
        action, destination, remaining = self._action
        if action == UnitAction.MOVING and isinstance(destination, tuple) and destination != self._board_position:
            return destination, remaining, self._move_speed
        return None
    
    _action: tuple[UnitAction, None | tuple[int, int] | Unit, int] = (UnitAction.IDLE, None, 0)
    """
    if action[0] == Action.IDLE, then action[1] is None\n
    if action[0] == Action.MOVING, then action[1] is tuple[int, int]\n
    if action[0] == Action.ATTACKING, then action[1] is Unit

    action[2] is the number of ticks remaining for the action to complete
    """
    DESCRIPTION: ClassVar[str] = ""
    COST: ClassVar[int]
    UPKEEP: ClassVar[int]
    UPGRADES: ClassVar[dict[UpgradeId, Upgrade]] = {}
    _target: Unit | None = None

    _move_speed: int
    """
    in ticks needed to move one square
    """
    _range: float

    _attack_speed: int
    """
    in ticks needed to attack
    """
    _damage: int

    _max_health: int
    _defense: int

    _game_state: GameState
    def __init__(self, position: tuple[int, int], game_state: GameState) -> None:
        self._board_position = position
        self.starting_position = position
        self._game_state = game_state
        self._health = self._max_health
        self.upgrades: list[UpgradeId] = []

    @property
    def level(self) -> int:
        return 1 + len(self.upgrades)

    def available_upgrades(self) -> dict[UpgradeId, Upgrade]:
        last_upgrade = self.upgrades[-1] if self.upgrades else None
        return {
            key: upgrade
            for key, upgrade in self.UPGRADES.items()
            if upgrade.prerequisite is last_upgrade and key not in self.upgrades
        }

    def apply_upgrades(self, upgrades: Sequence[UpgradeId]) -> None:
        for upgrade in upgrades:
            if upgrade not in self.available_upgrades():
                raise ValueError(f"{upgrade.name} is unavailable for {self.unit_type.name}")
            self._apply_upgrade_effect(upgrade)
            self.upgrades.append(upgrade)

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        raise ValueError(f"{upgrade.name} has no effect defined for {self.unit_type.name}")

    def combat_state(self) -> dict[str, object]:
        action, destination, remaining = self._action
        return {
            "start": self.starting_position,
            "position": self._board_position,
            "type": self.unit_type.name,
            "upgrades": [upgrade.value for upgrade in self.upgrades],
            "health": self._health,
            "target": self._target.starting_position if self._target is not None else None,
            "action": action.name,
            "destination": destination.starting_position if isinstance(destination, Unit) else destination,
            "remaining": remaining,
        }

    def tick(self) -> tuple[int, int] | Unit | None:
        """Advance the action timer and report any move or attack due this tick."""
        match self._action[0]:
            case UnitAction.IDLE:
                self.update_action()
            case UnitAction.MOVING:
                return self._tick_movement()
            case UnitAction.ATTACKING:
                return self._tick_attack()
        return None

    def _tick_movement(self) -> tuple[int, int] | None:
        assert type(self._action[1]) is tuple
        board = self._game_state.board
        if self._action[1] == self._board_position or board.unit_at(self._action[1]) is not None:
            self.update_action()
        elif self._action[2] != 0:
            self._action = (UnitAction.MOVING, self._action[1], self._action[2] - 1)
        else:
            destination = self._action[1]
            self._action = (UnitAction.IDLE, None, 0)
            return destination
        return None

    def _tick_attack(self) -> Unit | None:
        assert isinstance(self._action[1], Unit)
        if not self._action[1].alive:
            self.update_action()
        elif self._action[2] != 0:
            self._action = (UnitAction.ATTACKING, self._action[1], self._action[2] - 1)
        else:
            target = self._action[1]
            self._action = (UnitAction.IDLE, None, 0)
            return target
        return None

    @property
    def alive(self) -> bool:
        return self._health > 0

    @property
    def health_fraction(self) -> float:
        return self._health / self._max_health

    def move_to(self, destination: tuple[int, int]) -> None:
        board = self._game_state.board
        board.remove_unit(self)
        self._board_position = destination
        board.add_unit(self)

    def cancel_move(self, unavailable: set[tuple[int, int]]) -> None:
        self.update_action(unavailable)

    def attack(self, target: Unit) -> None:
        target._take_damage(self._damage)
        if not self._in_range(target):
            self._target = None # This is a bandaid fix, but it works

    def update_action(self, unavailable: set[tuple[int, int]] | None = None) -> None:
        if self._target is None or not self._target.alive:
            self._target = self._find_target()
        if self._target is None:
            self._action = (UnitAction.IDLE, None, 0)
        elif not self._in_range(self._target):
            destination = self._pathfind(unavailable)
            duration = 1 if destination == self._board_position else self._move_speed
            self._action = (UnitAction.MOVING, destination, duration)
        else:
            self._action = (UnitAction.ATTACKING, self._target, self._attack_speed)

    def _find_target(self) -> Unit | None:
        """
        Returns the closest enemy unit
        """
        enemies = self._game_state.enemy_of_unit(self).units
        closest : Unit | None = None
        closest_distance = float('inf')
        for unit in enemies:
            if not unit.alive:
                continue
            distance = self._distance_to(unit)
            if distance < closest_distance:
                closest = unit
                closest_distance = distance
            elif distance == closest_distance:
                assert closest is not None
                if self._target_tiebreaker(unit) < self._target_tiebreaker(closest):
                    closest = unit
        return closest

    @staticmethod
    def _target_tiebreaker(unit: Unit) -> tuple[float, tuple[int, int]]:
        """Break ties by distance from the middle row, then by tile coordinates."""
        # choose the one closest to the middle of the board on the y axis
        position = unit.get_board_position()
        distance_from_middle = math.fabs(position[1] - (BOARD_SIZE_Y - 1) / 2)
        return distance_from_middle, position
        
    def _distance_to(self, unit: Unit) -> float:
        x1, y1 = self._board_position
        x2, y2 = unit.get_board_position()
        # Euclidean distance
        return math.dist((x1, y1), (x2, y2))

    def _in_range(self, unit: Unit) -> bool:
        return self._distance_to(unit) <= self._range
    
    def _pathfind(self, unavailable: set[tuple[int, int]] | None = None) -> tuple[int, int]:
        """
        Find the next step into attack range, or return the current tile to wait.
        Yes, this `unavailable` parameter is hella spaghetti code, but i dont care.
        """
        start = self._board_position
        if self._target is None or self._in_range(self._target):
            return start

        target = self._target.get_board_position()
        neighbors = self._empty_neighbors(start, unavailable)
        first_step = self._find_step_into_range(target, neighbors, unavailable)
        if first_step is not None:
            return first_step
        return self._step_closer(target, neighbors)

    def _empty_neighbors(self, cell: tuple[int, int], unavailable: set[tuple[int, int]] | None) -> list[tuple[int, int]]:
        board = self._game_state.board
        x, y = cell
        neighbors: list[tuple[int, int]] = []
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if unavailable is not None and (nx, ny) in unavailable:
                continue
            if 0 <= nx < BOARD_SIZE_X and 0 <= ny < BOARD_SIZE_Y and board.unit_at((nx, ny)) is None:
                neighbors.append((nx, ny))
        return neighbors

    def _find_step_into_range(
        self, target: tuple[int, int], neighbors: list[tuple[int, int]], unavailable: set[tuple[int, int]] | None,
    ) -> tuple[int, int] | None:
        visited = {self._board_position, *neighbors}
        # Each entry is a tile to explore and the first step taken to reach it.
        queue = deque((cell, cell) for cell in neighbors)
        while queue:
            cell, first_step = queue.popleft()
            if math.dist(cell, target) <= self._range:
                return first_step
            for neighbor in self._empty_neighbors(cell, unavailable):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, first_step))
        return None

    def _step_closer(self, target: tuple[int, int], neighbors: list[tuple[int, int]]) -> tuple[int, int]:
        start = self._board_position
        closest = min(neighbors, key=partial(math.dist, target), default=start)
        return closest if math.dist(closest, target) < math.dist(start, target) else start
    
    def _take_damage(self, damage: int) -> None:
        damage = max(damage - self._defense, 1)
        self._health -= damage

    def stat_lines(self) -> list[str]:
        return [
            f"HP {self._health}/{self._max_health}",
            f"DMG {self._damage}  DEF {self._defense}",
            f"Range {self._range:g}",
            f"Atk every {self._attack_speed / COMBAT_TICKS_PER_SECOND:g}s",
            f"Move every {self._move_speed / COMBAT_TICKS_PER_SECOND:g}s",
        ]