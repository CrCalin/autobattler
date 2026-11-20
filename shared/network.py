from msgspec import Struct
from enum import Enum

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

type Event = AuthenticateEvent | AuthenticateResponseEvent | MessageEvent | DisconnectEvent | JoinQueueEvent | LeaveQueueEvent | MatchMadeEvent
