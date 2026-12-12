from server.network import GameConnection
from server.server_event import ServerEvent

class ClientInfo:
    def __init__(self, conn: GameConnection) -> None:
        self.conn = conn
        self.username: str | None = None
        self.server_event: ServerEvent | None = None
