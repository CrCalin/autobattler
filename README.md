The architecture is simple in concept:
- `shared/` = logic of the game and other shared code
- `server/` = server that connects players and hosts lobbies
- `client/` = client that connects to the server, and displays the game visually

The server is authoritative, the client is just a view into the gamestate. The client also runs the game logic, checking whether it differs from the server via hashes. Only at the end of a game turn does the server send the entire gamestate to the client for a resync.

User actions are stored as events. This allows easy verification of the user's input on the server, and allows easy undoing of actions. The user's inputs are only sent to the server when they lock in a turn.

The server's networking is AsyncIO, to support multiple clients without creating a thread per client. The client's networking is synchronous, on a background thread, to avoid blocking the Arcade game loop. Since each client has exactly one connection to the server, using a single thread is sufficient.


Read further in each subfolder's READMEs for more info.

Requires python 3.14+

TODO: Remove all `assert`s, and replace with proper error handling.