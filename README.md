# Autobattler

**Repository: https://github.com/CrCalin/autobattler**

A two-player online strategy game. Each round, both players secretly spend their resources on units, buildings and upgrades. Then the armies fight automatically, and the losing castle takes damage equal to the total level of the surviving enemy units. The first castle to reach 0 HP loses.

- **4 units:** Fighter, Tank, Mage and Ranger, each with its own upgrade paths.
- **3 buildings:** Bank (gold), Lumber Mill (wood) and Mine (iron), each with its own upgrades. A fully upgraded Mine also produces gems, which pay for the strongest unit upgrades.
- **Economy:** income every round, and an upkeep cost for every unit. Units you can't pay for are dismissed.
- **Animated combat:** projectiles, melee attacks, explosions, healing beams, damage numbers, screen shake and sound effects.

| Preparation | Combat |
|---|---|
| ![Preparation phase](docs/preparation.jpg) | ![Combat phase](docs/combat.jpg) |

## Technologies

- **Python 3.14**
- **[Arcade](https://api.arcade.academy/)** (on top of pyglet): window, graphics and input
- **[websockets](https://websockets.readthedocs.io/)**: communication between the server and the clients
- **[msgspec](https://jcristharif.com/msgspec/)**: typed messages, encoded as MessagePack
- **[Pillow](https://pillow.readthedocs.io/)**: sprite processing (outlines, mirrored sprites)

## How to run

Requires **Python 3.14 or newer**. Run all the commands from the project folder.

**Windows**

```
py -3.14 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
run_demo.bat
```

`run_demo.bat` starts one server and two clients.

If installing Arcade fails on Windows, it may need the Microsoft Visual C++ Build Tools.<br>
`winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"`

**Linux / macOS**

```
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Then start the server and two clients, each in its own terminal (with the environment activated):

```
python main.py server
python main.py client
python main.py client
```

The server runs on `localhost:8765`, so both clients must be on the same computer as the server.

## How to play

1. Log in on each client with a different username (4 to 32 letters, digits or `_`).
2. Click **Queue** on both clients. The match starts once two players are in the queue.
3. Pick a unit or building from the shop, then click a free tile on your side to place it.
4. Click one of your units or buildings to see its stats, upgrade it or sell it.
5. Press **Ready**. The fight starts when both players are ready.

| Key | Action |
|---|---|
| `1`–`7` | Pick from the shop |
| `Esc` | Cancel the selection |
| `Ctrl+Z` | Undo |
| `S` | Sell |
| `Enter` | Ready |
| `H` | Show the keybinds |

## Architecture

The architecture is simple in concept:
- `shared/` = logic of the game and other shared code
- `server/` = server that connects players and hosts lobbies
- `client/` = client that connects to the server, and displays the game visually

The server is authoritative, the client is just a view into the gamestate. The client also runs the game logic, checking whether it differs from the server via hashes. Only at the end of a game turn does the server send the entire gamestate to the client for a resync.

The client records each preparation change as a [`PlayerAction`](./shared/game/player_action.py) so it can undo it and the server can check it. The client sends the queue on Ready. If the server rejects an action, the client replays the valid actions before it and lets the player try again.

The server's networking is AsyncIO, to support multiple clients without creating a thread per client. The client's networking is synchronous, on a background thread, to avoid blocking the Arcade game loop. Since each client has exactly one connection to the server, using a single thread is sufficient.


Read further in each subfolder's READMEs for more info.

## Individual contributions

### Calin ([CrCalin](https://github.com/CrCalin))

Designed the game's architecture and built the first fully playable multiplayer version:

- **Networking:** the authoritative server, client connection, event-based communication, username authentication, matchmaking and match lobbies.
- **Combat:** the deterministic, tick-based combat simulation, initial pathfinding implementation, targeting and attack resolution.
- **Synchronization:** client-side combat simulation, per-tick hash validation to detect desynchronization and automatic resynchronization at the end of each round.
- **Match flow:** preparation and combat phases, unit and building placement, selling, undo, server-side action validation, castle damage and victory/defeat conditions.
- **Economy:** the resource system, round income, building production, unit upkeep and affordability checks
- **Content and progression:** the unit, unit-upgrade and building, along with initial basic test implementation of Fighter unit, the Power Strike upgrade and the Bank building.
- **Interface:** connection and authentication screens, main menu, battlefield, shops, upgrade panel, resource displays, health bars, level indicators, team colors and placement overlays.
- **Combat visualization:** combat playback, unit movement, attack indicators, hit effects and castle damage animations.
- **Documentation and tooling:** folder-specific READMEs, guide for adding new game content and a demo script for launching a server and two clients.

### Tudor ([TudorGabrielDanciu](https://github.com/TudorGabrielDanciu))

Expanded the content and the interface, then refactored and fixed the code:

- **Units:** the Tank, Mage and Ranger, their upgrade paths (including the Ranger's Sniper, which shoots the farthest enemy instead of the closest, and the Mage's area of effect damage and healing), and more upgrades for the Fighter.
- **Buildings:** the Lumber Mill and the Mine, the upgrade system for buildings, and upgrades for all of them (including the Bank's Barracks, which lowers the upkeep of every unit), which are kept from one round to the next.
- **Interface:** tooltips with stats, descriptions for units and buildings, the income per round of each resource, shop prices with icons, and highlighted tiles when placing something.
- **Controls:** keyboard shortcuts, the keybinds menu and its button, and deselecting by clicking or pressing the key again.
- **Combat visuals:** floating damage and healing numbers, mirrored enemy sprites, flying arrows and fireballs and melee attack animations.
- **Refactoring:** `Tile` and `Position` types used across the project, shared code for units and buildings (upgrades, buying, selling, network messages), a single tooltip class for both, and cleanup of the unit, game scene, shop, login, menu and server state code.
- **Bug fixes:** a player getting stuck when their opponent disconnects, Tanks circling each other forever, projectiles missing moving units, and repeated login requests.
- **Balance:** tuned the unit and upgrade numbers using simulated fights.

### Use of AI tools

We used AI assistants during development. On Tudor's side, Claude Code was used for explanations, code review, debugging and testing, and it also wrote part of the code, especially the refactoring, the bug fixes, the balance changes, the melee attack animations and the sound effects, as well as this README.

## Difficulties and solutions

- **The client and the server could disagree about a fight.** Both simulate the same combat, so any small difference changes the result. We made the simulation deterministic, compare a hash of the game state at every tick, and resynchronize the client at the end of each round.
- **Two units could move into the same tile.** Units now reserve the tile they are moving to, and clear priority rules decide who gets it.
- **Building upgrades were lost between rounds.** The round result didn't include them, and `Building` objects can't be sent over the network directly. The server now sends a simple description (kind and upgrades), and the client rebuilds the building from it.
- **Units and buildings had the same logic written twice.** Upgrades, buying, selling and network messages each had two versions. We moved the common part into a shared parent class and shared functions.
- **Two Tanks could circle each other forever.** They couldn't attack diagonally, so when they were diagonal to each other, both stepped aside at the same moment and ended up diagonal again. We noticed it while playing, found the cause by simulating every starting position, and fixed it by letting Tanks reach diagonally.
- **Projectiles missed moving units.** They flew to the tile where the target was when the shot was fired. Now they follow the place where the target is drawn.
- **A player got stuck if their opponent disconnected.** The server only removed the player who left. Now it ends the match and tells the other player that they won.
- **Coordinates were confusing.** Board tiles and screen pixels were both plain `(x, y)` pairs. We replaced them with two separate types, `Tile` and `Position`.
- **Some units and upgrades were much too strong.** Fighters won 97% of simulated fights against Tanks at equal gold. We simulated hundreds of fights for each matchup and adjusted the damage numbers, which made that matchup roughly even.
