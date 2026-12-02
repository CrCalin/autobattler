# Scenes

Each scene inherits from [`Scene`](./scene.py). In `on_update()`, handle the events your scene needs and pass the others to the default handlers. [`ConnectScene`](./connect.py) handles the initial connection, and so differs from the template structure.

### Template:
```python
from queue import Empty

def on_update(self, delta_time: float) -> None:
    while True:
        try:
            event = self._game.client_events.get_nowait()
        except Empty:
            break

        self._game.default_client_event_handler(event)

    if self._game.conn is None:
        self._game.attempt_reconnection()
        return
    for event in self._game.conn.poll():
        self._game.default_network_event_handler(event)
```
Use match-case statements to differentiate between the different events.

[`game.py`](./game.py) handles input and round transitions. The [game objects](./game_objects/README.md) handle the board, shops, HUD, and local preparation. [`combat_playback.py`](./combat_playback.py) runs combat and draws the effects.

# UI

The default way of working with UI in arcade is very annoying, so i made a helper: [`tree_from_dict(...)`](../ui_helpers.py)

This function takes nested dictionaries and sets up the children of the UI elements.

The workflow is:
1. write a `_init_ui(self)` function
1. define each element in a local variable
1. if you need a reference to the element later, store it in a member variable instead
1. call `tree_from_dict` with a dictionary structured like the tree you want to build
1. `add()` the root of that tree to `self.ui`

### Example: see [`_init_ui()`](./authenticate.py)

This UI workflow does not apply to the Game scene, as it doesn't use the GUI part of arcade, rather just draws buttons as sprites and checks clicks manually. This is because arcade doesn't easily handle scaling the UI with window size, and i'm not maintaining callbacks to make it happen.
