from server.network import GameConnection
from server.server_event import ServerEvent

class ClientInfo:
    conn: GameConnection
    username: str | None = None
    server_event: ServerEvent | None = None

    def __init__(self, conn: GameConnection) -> None:
        self.conn = conn