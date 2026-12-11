from msgspec import Struct
from enum import Enum

from shared.game.building import BuildingKind
from shared.game.geometry import Tile
from shared.game.player_action import ActionRejection, PreparationAction
from shared.game.units.unit import UnitType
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

class MessageEvent(EventBase): # For debuging only, TODO: remove in final build
    message: str

# NOTE: You almost always want to handle this event when polling in the client (aka call the default handler)
class DisconnectEvent(EventBase):
    pass

class JoinQueueEvent(EventBase):
    pass

class LeaveQueueEvent(EventBase):
    pass

class MatchMadeEvent(EventBase):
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


# Dismissed tiles in server board coordinates, for player 0 then player 1.
type DismissedUnits = tuple[list[Tile], list[Tile]]


class RoundResultEvent(EventBase):
    round_number: int
    outcome: RoundOutcome
    # Player 0's units, then player 1's units, in server board coordinates.
    formations: tuple[list[FormationUnit], list[FormationUnit]]
    resources: dict[str, int] # Resource names and amounts for the receiving player.
    # Building kinds by slot for player 0, then player 1.
    buildings: tuple[dict[int, BuildingKind], dict[int, BuildingKind]]
    player_index: int
    tick_hashes: list[bytes]
    castle_damage: int # Damage dealt to the losing castle, or zero on a draw.
    castle_health: int
    enemy_castle_health: int
    dismissed_units: DismissedUnits


type Event = (
    AuthenticateEvent | AuthenticateResponseEvent | MessageEvent | DisconnectEvent | JoinQueueEvent | 
    LeaveQueueEvent | MatchMadeEvent | ReadyEvent | ReadyResultEvent | RoundResultEvent
)
