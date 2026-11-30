import asyncio

from server.client_info import ClientInfo
from server.network import GameConnection
from typing import TYPE_CHECKING

from server.server_event import ServerEvent
from shared.game.game_state import GameState
from shared.network import MatchMadeEvent

class ServerState:
    _clients: dict[str, ClientInfo] = {}
    _matchmaking_queue: list[str] = []
    _lobbies: dict[ClientInfo, GameState] = {}

    def add_client(self, client: ClientInfo):
        if client.username is not None:
            self._clients[client.username] = client

    def remove_client(self, client: ClientInfo):
        if client.username is not None:
            if client.username in self._matchmaking_queue:
                self.remove_from_matchmaking_queue(client.username)
                
            self._clients.pop(client.username, None)

    def get_clients(self) -> list[str]:
        return list(self._clients.keys())

    async def add_to_matchmaking_queue(self, username: str):
        # The only reason this "matchmaking queue" is a list, is because i'm gonna pretend it's a more complex matchmaking system
        # It just matches the first two players to click the "ready to play" button.
        self._matchmaking_queue.append(username)

        if len(self._matchmaking_queue) >= 2:
            await asyncio.gather(
                self._clients[self._matchmaking_queue[0]].conn.send(MatchMadeEvent()),
                self._clients[self._matchmaking_queue[1]].conn.send(MatchMadeEvent()),
            )
            client1 = self._matchmaking_queue.pop(0)
            client2 = self._matchmaking_queue.pop(0)

            self._clients[client1].server_event = ServerEvent.MATCH_MADE
            self._clients[client2].server_event = ServerEvent.MATCH_MADE
            
            lobby = GameState()
            self._lobbies[self._clients[client2]] = lobby
            self._lobbies[self._clients[client1]] = lobby
        
    def get_lobby(self, client: ClientInfo) -> GameState:
        return self._lobbies[client]

    def remove_from_matchmaking_queue(self, username: str):
        self._matchmaking_queue.remove(username)