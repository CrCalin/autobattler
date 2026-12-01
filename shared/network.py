from msgspec import Struct
from enum import Enum

from shared.game.player_action import ActionRejection, PreparationAction
from shared.game.player_state import BuildingKind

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


class RoundResultEvent(EventBase):
    round_number: int
    outcome: RoundOutcome
    # Player 0's tiles, then player 1's tiles, in server board coordinates.
    formations: tuple[list[tuple[int, int]], list[tuple[int, int]]]
    resources: dict[str, int] # Resource names and amounts for the receiving player.
    # Building kinds by slot for player 0, then player 1.
    buildings: tuple[dict[int, BuildingKind], dict[int, BuildingKind]]
    player_index: int
    tick_hashes: list[bytes]
    castle_damage: int # Damage dealt to the losing castle, or zero on a draw.
    castle_health: int
    enemy_castle_health: int
    dismissed_units: list[tuple[int, int]] # Receiving player's dismissed units in server board coordinates.


type Event = (
    AuthenticateEvent | AuthenticateResponseEvent | MessageEvent | DisconnectEvent | JoinQueueEvent | 
    LeaveQueueEvent | MatchMadeEvent | ReadyEvent | ReadyResultEvent | RoundResultEvent
)
