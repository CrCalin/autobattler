import asyncio

from server.client_info import ClientInfo
from server.network import GameConnection
from typing import TYPE_CHECKING

from server.server_event import ServerEvent
from shared.game.game_state import GameState
from shared.network import MatchMadeEvent


class Lobby:
    def __init__(self, players: tuple[ClientInfo, ClientInfo]) -> None:
        # Tuple order matches the player indexes in GameState.
        self.players = players
        self.game_state = GameState()
        self.round_number = 1


class ServerState:
    _clients: dict[str, ClientInfo] = {}
    _matchmaking_queue: list[str] = []
    _lobbies: dict[ClientInfo, Lobby] = {}

    def add_client(self, client: ClientInfo) -> None:
        if client.username is not None:
            self._clients[client.username] = client

    def remove_client(self, client: ClientInfo) -> None:
        self._lobbies.pop(client, None)
        if client.username is not None:
            if client.username in self._matchmaking_queue:
                self.remove_from_matchmaking_queue(client.username)
                
            self._clients.pop(client.username, None)

    def get_clients(self) -> list[str]:
        return list(self._clients.keys())

    async def add_to_matchmaking_queue(self, username: str) -> None:
        # The only reason this "matchmaking queue" is a list, is because i'm gonna pretend it's a more complex matchmaking system
        # It just matches the first two players to click the "ready to play" button.
        self._matchmaking_queue.append(username)

        if len(self._matchmaking_queue) >= 2:
            client1 = self._matchmaking_queue.pop(0)
            client2 = self._matchmaking_queue.pop(0)

            self._clients[client1].server_event = ServerEvent.MATCH_MADE
            self._clients[client2].server_event = ServerEvent.MATCH_MADE
            
            lobby = Lobby((self._clients[client1], self._clients[client2]))
            self._lobbies[self._clients[client2]] = lobby
            self._lobbies[self._clients[client1]] = lobby

            await asyncio.gather(
                self._clients[client1].conn.send(MatchMadeEvent()),
                self._clients[client2].conn.send(MatchMadeEvent()),
            )
        
    def get_lobby(self, client: ClientInfo) -> Lobby:
        return self._lobbies[client]

    def finish_match(self, lobby: Lobby) -> None:
        for player in lobby.players:
            self._lobbies.pop(player, None)
            player.server_event = ServerEvent.MATCH_ENDED

    def remove_from_matchmaking_queue(self, username: str) -> None:
        self._matchmaking_queue.remove(username)
