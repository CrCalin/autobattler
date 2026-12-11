import math
from collections import deque
from collections.abc import Sequence
from dataclasses import dataclass
from enum import IntEnum
from functools import partial
from typing import ClassVar, NamedTuple, TYPE_CHECKING

from ..constants import BOARD_SIZE_X, BOARD_SIZE_Y, COMBAT_TICKS_PER_SECOND
from ..upgrade import Upgrade, UpgradeId
from .actions import UnitAction

if TYPE_CHECKING:
    from ..game_state import GameState

# A board tile, as (x, y).
class Tile(NamedTuple):
    x: int
    y: int

class UnitType(IntEnum):
    RANGER = 0
    MAGE = 1
    FIGHTER = 2
    TANK = 3


@dataclass(frozen=True)
class _Action:
    """
    What the unit is currently doing.\n
    if kind == IDLE, then goal is None\n
    if kind == MOVING, then goal is the destination tile\n
    if kind == ATTACKING, then goal is the Unit being attacked

    ticks_left is the number of ticks remaining for the action to complete
    """
    kind: UnitAction
    goal: Tile | Unit | None = None
    ticks_left: int = 0


_IDLE = _Action(UnitAction.IDLE)


class Unit:
    unit_type: ClassVar[UnitType]
    DESCRIPTION: ClassVar[str] = ""
    COST: ClassVar[int] # initial cost, in gold
    UPKEEP: ClassVar[int] # per turn, in gold
    UPGRADES: ClassVar[dict[UpgradeId, Upgrade]] = {}

    # Stats, set by each subclass before calling super().__init__()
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

    # Setup

    def __init__(self, position: Tile, game_state: GameState) -> None:
        self._board_position = position
        self.starting_position = position
        self._game_state = game_state
        self._health = self._max_health
        self.upgrades: list[UpgradeId] = []
        self._target: Unit | None = None
        self._action = _IDLE

    # Upgrades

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

    # State

    def get_board_tile(self) -> Tile:
        """Returns the cell the unit is in"""
        return self._board_position

    @property
    def alive(self) -> bool:
        return self._health > 0

    @property
    def health_fraction(self) -> float:
        return self._health / self._max_health

    def get_movement(self) -> tuple[Tile, int, int] | None:
        """
        Return (destination tile, ticks remaining, initial move timer) while moving.
        Relies on the unit's move speed not changing during the move.
        """
        destination = self._action.goal
        if self._action.kind == UnitAction.MOVING and isinstance(destination, tuple) and destination != self._board_position:
            return destination, self._action.ticks_left, self._move_speed
        return None

    def combat_state(self) -> dict[str, object]:
        """Everything that goes into the combat hash, so both sides can check they agree."""
        target = self._action.goal
        return {
            "start": self.starting_position,
            "position": self._board_position,
            "type": self.unit_type.name,
            "upgrades": [upgrade.value for upgrade in self.upgrades],
            "health": self._health,
            "target": self._target.starting_position if self._target is not None else None,
            "action": self._action.kind.name,
            "destination": target.starting_position if isinstance(target, Unit) else target,
            "remaining": self._action.ticks_left,
        }

    def stat_lines(self) -> list[str]:
        """The lines shown in the tooltip."""
        return [
            f"HP {self._health}/{self._max_health}",
            f"DMG {self._damage}  DEF {self._defense}",
            f"Range {self._range:g}",
            f"Atk every {self._attack_speed / COMBAT_TICKS_PER_SECOND:g}s",
            f"Move every {self._move_speed / COMBAT_TICKS_PER_SECOND:g}s",
        ]

    # Ticking

    def tick(self) -> Tile | Unit | None:
        """Advance the action timer and report any move or attack due this tick."""
        match self._action.kind:
            case UnitAction.IDLE:
                self.update_action()
            case UnitAction.MOVING:
                return self._tick_movement()
            case UnitAction.ATTACKING:
                return self._tick_attack()
        return None

    def _tick_movement(self) -> Tile | None:
        destination = self._action.goal
        if not isinstance(destination, tuple):
            raise TypeError(f"A moving unit needs a destination tile, got {destination}")

        if destination == self._board_position or self._game_state.board.unit_at(destination) is not None:
            self.update_action()
        elif self._action.ticks_left != 0:
            self._action = _Action(UnitAction.MOVING, destination, self._action.ticks_left - 1)
        else:
            self._action = _IDLE
            return destination
        return None

    def _tick_attack(self) -> Unit | None:
        target = self._action.goal
        if not isinstance(target, Unit):
            raise TypeError(f"An attacking unit needs a target unit, got {target}")

        if not target.alive:
            self.update_action()
        elif self._action.ticks_left != 0:
            self._action = _Action(UnitAction.ATTACKING, target, self._action.ticks_left - 1)
        else:
            self._action = _IDLE
            return target
        return None

    # Actions (called by GameState once a tick's moves and attacks are resolved)

    def update_action(self, unavailable: set[Tile] | None = None) -> None:
        """Pick a target if needed, then decide whether to wait, move towards it, or attack it."""
        if self._target is None or not self._target.alive:
            self._target = self._find_target()

        if self._target is None:
            self._action = _IDLE
        elif not self._in_range(self._target):
            destination = self._pathfind(unavailable)
            duration = 1 if destination == self._board_position else self._move_speed
            self._action = _Action(UnitAction.MOVING, destination, duration)
        else:
            self._action = _Action(UnitAction.ATTACKING, self._target, self._attack_speed)

    def move_to(self, destination: Tile) -> None:
        board = self._game_state.board
        board.remove_unit(self)
        self._board_position = destination
        board.add_unit(self)

    def cancel_move(self, unavailable: set[Tile]) -> None:
        self.update_action(unavailable)

    def attack(self, target: Unit) -> None:
        target._take_damage(self._damage)
        if not self._in_range(target):
            self._target = None # This is a bandaid fix, but it works

    def _take_damage(self, damage: int) -> None:
        damage = max(damage - self._defense, 1)
        self._health -= damage

    # Targeting

    def _find_target(self) -> Unit | None:
        """
        Returns the closest enemy unit
        """
        enemies = [unit for unit in self._game_state.enemy_of_unit(self).units if unit.alive]
        return min(enemies, key=lambda unit: (self._distance_to(unit), self._target_tiebreaker(unit)), default=None)

    @staticmethod
    def _target_tiebreaker(unit: Unit) -> tuple[float, Tile]:
        """Break ties by distance from the middle row, then by tile coordinates."""
        # choose the one closest to the middle of the board on the y axis
        position = unit.get_board_tile()
        distance_from_middle = math.fabs(position[1] - (BOARD_SIZE_Y - 1) / 2)
        return distance_from_middle, position

    def _distance_to(self, unit: Unit) -> float:
        # Euclidean distance
        return math.dist(self._board_position, unit.get_board_tile())

    def _in_range(self, unit: Unit) -> bool:
        return self._distance_to(unit) <= self._range

    # Pathfinding

    def _pathfind(self, unavailable: set[Tile] | None = None) -> Tile:
        """
        Find the next step into attack range, or return the current tile to wait.
        Yes, this `unavailable` parameter is hella spaghetti code, but i dont care.
        """
        start = self._board_position
        if self._target is None or self._in_range(self._target):
            return start

        target = self._target.get_board_tile()
        neighbors = self._empty_neighbors(start, unavailable)
        first_step = self._find_step_into_range(target, neighbors, unavailable)
        if first_step is not None:
            return first_step
        return self._step_closer(target, neighbors)

    def _empty_neighbors(self, cell: Tile, unavailable: set[Tile] | None) -> list[Tile]:
        board = self._game_state.board
        x, y = cell
        neighbors: list[Tile] = []
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if unavailable is not None and (nx, ny) in unavailable:
                continue
            if 0 <= nx < BOARD_SIZE_X and 0 <= ny < BOARD_SIZE_Y and board.unit_at((nx, ny)) is None:
                neighbors.append(Tile(nx, ny))
        return neighbors

    def _find_step_into_range(
        self, target: Tile, neighbors: list[Tile], unavailable: set[Tile] | None,
    ) -> Tile | None:
        """Breadth-first search for the nearest tile in range of the target, returning the first step towards it."""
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

    def _step_closer(self, target: Tile, neighbors: list[Tile]) -> Tile:
        """Fallback when no tile in range is reachable: step to the neighbor closest to the target, if it's closer."""
        start = self._board_position
        closest = min(neighbors, key=partial(math.dist, target), default=start)
        return closest if math.dist(closest, target) < math.dist(start, target) else start
