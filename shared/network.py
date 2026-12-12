from msgspec import Struct
from enum import Enum

from shared.game.building import Building, BuildingKind, BUILDING_TYPES
from shared.game.game_state import GameState
from shared.game.geometry import Tile
from shared.game.player_action import ActionRejection, PreparationAction
from shared.game.units import UNIT_TYPES, Unit, UnitType
from shared.game.upgrade import UpgradeId

class EventBase(Struct, tag=True):
    pass

class AuthenticateEvent(EventBase):
    username: str

class AuthenticateResponseEvent(EventBase):
    class Response(Enum):
        OK = 0
        USERNAME_IN_USE = 1
        INVALID_USERNAME = 2
        ALREADY_AUTHENTICATED = 3

    response: Response

# NOTE: You almost always want to handle this event when polling in the client (aka call the default handler)
class DisconnectEvent(EventBase):
    pass

class JoinQueueEvent(EventBase):
    pass

class LeaveQueueEvent(EventBase):
    pass

class MatchMadeEvent(EventBase):
    pass

# The other player disconnected mid-match, so the player receiving this wins.
class OpponentLeftEvent(EventBase):
    pass

class ReadyEvent(EventBase):
    actions: list[PreparationAction]
    round_number: int = 1


class ReadyResultEvent(EventBase):
    invalid_action_index: int | None = None
    reason: ActionRejection | None = None
    round_number: int = 1


class RoundOutcome(Enum):
    WIN = "win"
    LOSS = "loss"
    DRAW = "draw"


class FormationUnit(Struct):
    tile: Tile
    unit_type: UnitType
    upgrades: tuple[UpgradeId, ...] = ()

    @staticmethod
    def from_unit(unit: Unit) -> FormationUnit:
        return FormationUnit(unit.get_board_tile(), unit.unit_type, tuple(unit.upgrades))

    def to_unit(self, game_state: GameState, *, mirrored: bool = False) -> Unit:
        """Rebuild the real unit, with its upgrades, from what the server sent."""
        tile = self.tile.mirrored() if mirrored else self.tile
        unit = UNIT_TYPES[self.unit_type](tile, game_state)
        unit.apply_upgrades(self.upgrades)
        return unit


class FormationBuilding(Struct):
    building_kind: BuildingKind
    upgrades: tuple[UpgradeId, ...] = ()

    @staticmethod
    def from_building(building: Building) -> FormationBuilding:
        return FormationBuilding(building.KIND, tuple(building.upgrades))

    def to_building(self) -> Building:
        """Rebuild the real building, with its upgrades, from what the server sent."""
        building = BUILDING_TYPES[self.building_kind]()
        building.apply_upgrades(self.upgrades)
        return building


# Dismissed tiles in server board coordinates, for player 0 then player 1.
type DismissedUnits = tuple[list[Tile], list[Tile]]


class RoundResultEvent(EventBase):
    round_number: int
    outcome: RoundOutcome
    # Player 0's units, then player 1's units, in server board coordinates.
    units: tuple[list[FormationUnit], list[FormationUnit]]
    resources: dict[str, int] # Resource names and amounts for the receiving player.
    # Player 0's buildings, then player 1's buildings, grouped by slots.
    buildings: tuple[dict[int, FormationBuilding], dict[int, FormationBuilding]]
    player_index: int
    tick_hashes: list[bytes]
    castle_damage: int # Damage dealt to the losing castle, or zero on a draw.
    castle_health: int
    enemy_castle_health: int
    dismissed_units: DismissedUnits


type Event = (
    AuthenticateEvent | AuthenticateResponseEvent | DisconnectEvent | JoinQueueEvent | 
    LeaveQueueEvent | MatchMadeEvent | OpponentLeftEvent | ReadyEvent | ReadyResultEvent | RoundResultEvent
)
