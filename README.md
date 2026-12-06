The architecture is simple in concept:
- `shared/` = logic of the game and other shared code
- `server/` = server that connects players and hosts lobbies
- `client/` = client that connects to the server, and displays the game visually

The server is authoritative, the client is just a view into the gamestate. The client also runs the game logic, checking whether it differs from the server via hashes. Only at the end of a game turn does the server send the entire gamestate to the client for a resync.

The client records each preparation change as a [`PlayerAction`](./shared/game/player_action.py) so it can undo it and the server can check it. The client sends the queue on Ready. If the server rejects an action, the client replays the valid actions before it and lets the player try again.

The server's networking is AsyncIO, to support multiple clients without creating a thread per client. The client's networking is synchronous, on a background thread, to avoid blocking the Arcade game loop. Since each client has exactly one connection to the server, using a single thread is sufficient.


Read further in each subfolder's READMEs for more info.

Requires python 3.14+
To install arcade on windows, you're gonna need some Microsoft Visual C++ build tools. Relevant command:
winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"

TODO: Remove all `assert`s, and replace with proper error handling.
