# Client

[`client.py`](./client.py)'s `GameWindow` is the entry point for the client. Run it from the project root with `python main.py client`.

The class manages the game window and the persistent data.
Each screen is represented with a `Scene` object.
The initial scene is the `ConnectScene`, which then leads to the `AuthenticateScene`, which then leads to the `MainMenuScene`. Matchmaking opens the `GameScene`.
Read more about how to create a scene in the [Scene README](./scenes/README.md)

[`sounds.py`](./sounds.py) plays the sound effects: `sounds.play(Sound.BUY)`.
