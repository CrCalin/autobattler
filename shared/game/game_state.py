from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass
from hashlib import blake2b
from math import dist
from typing import TYPE_CHECKING

from msgspec import msgpack

from shared.game.player_state import PlayerState, Resource
if TYPE_CHECKING:
    from .units.unit import Unit, UnitType
    from .upgrade import Upgradable, UpgradeId

from .board_state import BoardState
from .building import BUILDING_TYPES
from .constants import BOARD_SIZE_X, BOARD_SIZE_Y, BUILDING_COLUMNS, BUILDING_ROWS, COMBAT_TICK_LIMIT
from .geometry import Tile
from .player_action import (
    ActionRejection, PlaceBuildingAction, PlaceUnitAction, PreparationAction, SellBuildingAction, SellUnitAction, UpgradeBuildingAction,
    UpgradeUnitAction,
)
from .units import UNIT_TYPES

# A unit contending for a tile and the ticks remaining on its move timer.
type MoveContender = tuple[Unit, int]
type MoveClaims = dict[Tile, list[MoveContender]]
# The attacker and target of a hit that resolves this tick.
type Attack = tuple[Unit, Unit]

_BOARD_CENTER = ((BOARD_SIZE_X - 1) / 2, (BOARD_SIZE_Y - 1) / 2)

@dataclass
class CombatResult:
    winner: int | None
    tick_hashes: list[bytes]
    castle_damage: int

class GameState:
    _board: BoardState
    _player1: PlayerState
    _player2: PlayerState

    def __init__(self) -> None:
        self._board = BoardState()
        self._player1 = PlayerState()
        self._player2 = PlayerState()

    @property
    def board(self) -> BoardState:
        return self._board

    def player(self, player_index: int) -> PlayerState:
        return (self._player1, self._player2)[player_index]

    def apply_player_action(self, player_index: int, action: PreparationAction) -> ActionRejection | None:
        player = self.player(player_index)
        if isinstance(action, PlaceBuildingAction):
            return self._place_building(player, action)
        if isinstance(action, SellBuildingAction):
            return self._sell_building(player, action.slot)
        if isinstance(action, UpgradeBuildingAction):
            return self._upgrade_building(player, action.slot, action.upgrade)
        if not isinstance(action, (PlaceUnitAction, SellUnitAction, UpgradeUnitAction)):
            return ActionRejection.UNAVAILABLE

        tile = action.tile
        if not (0 <= tile.x < BOARD_SIZE_X // 2 and 0 <= tile.y < BOARD_SIZE_Y):
            return ActionRejection.OUTSIDE_TERRITORY

        # Both clients view their own territory on the left.
        if player_index == 1:
            tile = tile.mirrored()
        if isinstance(action, PlaceUnitAction):
            return self._place_unit(player, tile, action.unit_type)
        unit = self._board.unit_at(tile)
        if isinstance(action, UpgradeUnitAction):
            return self._upgrade_unit(player, unit, action.upgrade)
        # If we reach here it is sell unit
        if unit is None or not self._sell_unit(player, unit):
            return ActionRejection.NO_UNIT_TO_SELL
        return None

    def _place_unit(self, player: PlayerState, tile: Tile, unit_type: UnitType) -> ActionRejection | None:
        unit_class = UNIT_TYPES.get(unit_type)
        if unit_class is None:
            return ActionRejection.UNAVAILABLE
        if self._board.unit_at(tile) is not None:
            return ActionRejection.TILE_OCCUPIED
        if not player.can_afford(unit_class.COST):
            return ActionRejection.NOT_ENOUGH_RESOURCES
        self._pay(player, unit_class.COST)
        self.add_unit(player, unit_class(tile, self))
        return None

    def _upgrade_unit(self, player: PlayerState, unit: Unit | None, upgrade_id: UpgradeId) -> ActionRejection | None:
        if unit is None or unit not in player.units:
            return ActionRejection.NO_UNIT_TO_UPGRADE
        return self._buy_upgrade(player, unit, upgrade_id)

    def _place_building(self, player: PlayerState, action: PlaceBuildingAction) -> ActionRejection | None:
        building_type = BUILDING_TYPES.get(action.kind)
        if building_type is None:
            return ActionRejection.UNAVAILABLE
        if not 0 <= action.slot < BUILDING_COLUMNS * BUILDING_ROWS:
            return ActionRejection.INVALID_BUILDING_SLOT
        if action.slot in player.buildings:
            return ActionRejection.BUILDING_SLOT_OCCUPIED
        if not player.can_afford(building_type.COST):
            return ActionRejection.NOT_ENOUGH_RESOURCES
        self._pay(player, building_type.COST)
        player.buildings[action.slot] = building_type()
        return None

    def _upgrade_building(self, player: PlayerState, slot: int, upgrade_id: UpgradeId) -> ActionRejection | None:
        if not 0 <= slot < BUILDING_COLUMNS * BUILDING_ROWS:
            return ActionRejection.INVALID_BUILDING_SLOT

        building = player.buildings.get(slot)
        if building is None:
            return ActionRejection.NO_BUILDING_TO_UPGRADE
        return self._buy_upgrade(player, building, upgrade_id)

    def _buy_upgrade(self, player: PlayerState, upgradable: Upgradable, upgrade_id: UpgradeId) -> ActionRejection | None:
        """Used for both units and buildings."""
        upgrade = upgradable.available_upgrades().get(upgrade_id)
        if upgrade is None:
            return ActionRejection.UPGRADE_UNAVAILABLE
        if not player.can_afford(upgrade.cost):
            return ActionRejection.NOT_ENOUGH_RESOURCES
        upgradable.apply_upgrades((upgrade_id,))
        self._pay(player, upgrade.cost)
        return None

    @staticmethod
    def _pay(player: PlayerState, cost: dict[Resource, int]) -> None:
        for resource, amount in cost.items():
            player.resources[resource] -= amount

    @staticmethod
    def _refund(player: PlayerState, cost: dict[Resource, int]) -> None:
        for resource, amount in cost.items():
            player.resources[resource] += amount

    def _sell_building(self, player: PlayerState, slot: int) -> ActionRejection | None:
        if not 0 <= slot < BUILDING_COLUMNS * BUILDING_ROWS:
            return ActionRejection.INVALID_BUILDING_SLOT
        building = player.buildings.pop(slot, None)
        if building is None:
            return ActionRejection.NO_BUILDING_TO_SELL
        self._refund(player, building.COST)
        return None

    def replay_player_actions(
        self, player_index: int, actions: Sequence[PreparationAction],
    ) -> tuple[int, ActionRejection] | None:
        """Return the first rejected action's (zero-based index, reason), or None."""
        for index, action in enumerate(actions):
            if (reason := self.apply_player_action(player_index, action)) is not None:
                return index, reason
        return None

    def add_unit(self, player: PlayerState, unit: Unit) -> None:
        player.units.append(unit)
        self._board.add_unit(unit)

    def _remove_unit(self, player: PlayerState, unit: Unit) -> None:
        player.units.remove(unit)
        self._board.remove_unit(unit)

    def _sell_unit(self, player: PlayerState, unit: Unit) -> bool:
        if unit in player.units:
            self._remove_unit(player, unit)
            self._refund(player, unit.COST)
            return True
        
        return False

    def settle_round_economy(self, player: PlayerState) -> list[Tile]:
        """Pay income and upkeep, returning the tiles of any dismissed units."""
        for resource in Resource:
            player.resources[resource] += player.resource_income(resource)
        return self._collect_gold_upkeep(player)

    def _collect_gold_upkeep(self, player: PlayerState) -> list[Tile]:
        gold = player.resources[Resource.GOLD]
        upkeep = player.gold_upkeep
        dismissed: list[Tile] = []
        # Dismiss the newest recruits first.
        for unit in reversed(player.units.copy()):
            if upkeep <= gold:
                break
            if player.unit_upkeep(unit) == 0:
                continue
            self._remove_unit(player, unit)
            upkeep -= player.unit_upkeep(unit)
            dismissed.append(unit.get_board_tile())
        player.resources[Resource.GOLD] = gold - upkeep

        return dismissed
    
    def enemy_of_unit(self, unit: Unit) -> PlayerState:
        if unit in self._player1.units:
            return self._player2
        elif unit in self._player2.units:
            return self._player1
        else:
            # This should be unreachable
            raise ValueError("Unit is not owned by any player")

    def owner_of_unit(self, unit: Unit) -> PlayerState:
        if unit in self._player1.units:
            return self._player1
        elif unit in self._player2.units:
            return self._player2
        else:
            # This should be unreachable
            raise ValueError("Unit is not owned by any player")

    def combat_hash(self) -> bytes:
        # Starting tiles identify units even after they move or are removed from the board.
        players = [
            [unit.combat_state() for unit in sorted(player.units, key=lambda unit: unit.starting_tile)]
            for player in (self._player1, self._player2)
        ]
        board: list[Tile | None] = []
        for x in range(BOARD_SIZE_X):
            for y in range(BOARD_SIZE_Y):
                unit = self._board.unit_at(Tile(x, y))
                board.append(unit.starting_tile if unit is not None else None)
        return blake2b(msgpack.encode([players, board]), digest_size=8).digest()

    @staticmethod
    def simulate_combat(game_state: GameState, tick_limit: int = COMBAT_TICK_LIMIT) -> CombatResult:
        combat = deepcopy(game_state)
        tick_hashes: list[bytes] = []
        for _ in range(tick_limit):
            if not combat._player1.units or not combat._player2.units:
                break
            combat.tick()
            tick_hashes.append(combat.combat_hash())

        if combat._player1.units and not combat._player2.units:
            return CombatResult(0, tick_hashes, sum(unit.level for unit in combat._player1.units))
        if combat._player2.units and not combat._player1.units:
            return CombatResult(1, tick_hashes, sum(unit.level for unit in combat._player2.units))
        return CombatResult(None, tick_hashes, 0)
    
    def tick(self) -> list[Attack]:
        """
        Returns a list of who attacked who
        Each entry is (attacker, target).
        """
        if not self._player1.units or not self._player2.units:
            return []

        moves, attacks = self._advance_unit_actions()
        completed_moves, canceled_moves = self._resolve_finished_moves(moves)
        self._apply_attacks(attacks)
        self._remove_dead_units()

        for unit in completed_moves + [attacker for attacker, _ in attacks]:
            if unit.alive:
                unit.update_action()

        self._resolve_move_reservations(canceled_moves)
        return attacks

    def _advance_unit_actions(self) -> tuple[MoveClaims, list[Attack]]:
        """Return finished move claims and attacks ready to resolve."""
        # Moves that have finished counting down, grouped by destination tile.
        moves: MoveClaims = {}
        attacks: list[Attack] = []
        # All units read the same board and health before any actions resolve.
        for unit in (*self._player1.units, *self._player2.units):
            action = unit.tick()
            if isinstance(action, Tile):
                if action not in moves:
                    moves[action] = []
                moves[action].append((unit, 0))
            elif action is not None:
                attacks.append((unit, action))
        return moves, attacks

    @staticmethod
    def _move_priority(contender: MoveContender) -> tuple[int, int, int, float]:
        unit, remaining = contender
        # Higher values win: sooner arrival, higher class priority, higher level, then farther from center.
        return -remaining, unit.unit_type, unit.level, dist(unit.get_board_tile(), _BOARD_CENTER)

    def _move_winner(self, contenders: list[MoveContender]) -> Unit | None:
        contenders.sort(key=self._move_priority, reverse=True)
        if len(contenders) > 1 and self._move_priority(contenders[0]) == self._move_priority(contenders[1]):
            return None
        winner, _ = contenders[0]
        return winner

    def _resolve_finished_moves(self, moves: MoveClaims) -> tuple[list[Unit], dict[Unit, Tile]]:
        """Return units that moved and the rejected destinations of the units that lost."""
        completed: list[Unit] = []
        canceled_moves: dict[Unit, Tile] = {}
        for destination, contenders in moves.items():
            unit = self._move_winner(contenders)
            for contender, _ in contenders:
                if contender is not unit:
                    canceled_moves[contender] = destination
            if unit is None: # this check is after the for loop, since we can have 2 units tie in terms of priority, which means both of their moves are cancled
                continue
            unit.move_to(destination)
            completed.append(unit)
        return completed, canceled_moves

    @staticmethod
    def _apply_attacks(attacks: list[Attack]) -> None:
        # Apply each hit separately so armor and minimum damage apply per attack.
        for attacker, target in attacks:
            attacker.attack(target)

    def _remove_dead_units(self) -> None:
        for player in (self._player1, self._player2):
            for unit in player.units.copy():
                if not unit.alive:
                    self._board.remove_unit(unit)
                    player.units.remove(unit)

    def _resolve_move_reservations(self, canceled_moves: dict[Unit, Tile]) -> None:
        # A move holds its reservation until it finishes or loses to another contender.
        # Keep rejected tiles blocked for that unit until this tick finishes.
        unavailable: dict[Unit, set[Tile]] = {} # This only exists because the loop can go multiple times, and we dont want to check the same tile multiple times
        while True: # yes, while True, surely it won't run forever right?
            for unit, destination in canceled_moves.items():
                if unit.alive:
                    blocked = unavailable.setdefault(unit, set())
                    blocked.add(destination)
                    unit.cancel_move(blocked)
            canceled_moves = self._find_reservation_conflicts()
            if not canceled_moves:
                return

    def _find_reservation_conflicts(self) -> dict[Unit, Tile]:
        reservations, conflicts = self._collect_move_reservations()
        for destination, contenders in reservations.items():
            if len(contenders) == 1:
                continue
            winner = self._move_winner(contenders)
            for unit, _ in contenders:
                if unit is not winner:
                    conflicts[unit] = destination
        return conflicts

    def _collect_move_reservations(self) -> tuple[MoveClaims, dict[Unit, Tile]]:
        """Return claims on empty tiles and moves blocked by occupied tiles."""
        # Group in-progress moves by destination tile.
        reservations: MoveClaims = {}
        conflicts: dict[Unit, Tile] = {}
        for unit in self._player1.units + self._player2.units:
            movement = unit.get_movement()
            if movement is None:
                continue
            destination, remaining, _ = movement
            if self._board.unit_at(destination) is not None:
                conflicts[unit] = destination
            else:
                reservations.setdefault(destination, []).append((unit, remaining))

        return reservations, conflicts
