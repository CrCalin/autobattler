# Scenes

Each scene should have a `on_update()` method (inherited from arcade.gui.View), which should at least call the default client_event and network_event handlers, or handle them manually, unless you're doing something special (like in [`ConnectScene`](./connect.py))

### Template:
```python
def on_update(self, delta_time: float):
    while True:
        try:
            event = self.game.client_events.get_nowait()
        except Empty:
            break

        self.game.default_client_event_handler(event)

    if self.game.conn is None:
        self.game.attempt_reconnection()
        return
    for event in self.game.conn.poll():
        self.game.default_network_event_handler(event)
```
Use match-case statements to differentiate between the different events.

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
