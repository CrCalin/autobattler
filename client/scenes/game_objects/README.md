# Game objects

The pieces that make up the game scene.

- [`preparation.py`](./preparation.py) keeps the local game state and action queue, and handles undo.
- [`battlefield.py`](./battlefield.py) draws the board, buildings, and placement overlays. [`board.py`](./board.py) converts between tiles and screen positions.
- [`shops.py`](./shops.py) handles shop slots, prices, and what the player can afford.
- [`match_hud.py`](./match_hud.py) draws castle health, resources, status, and the Ready, Undo, and Sell buttons.
- [`upgrade_panel.py`](./upgrade_panel.py) shows the available upgrades for the selected unit or building.
- [`tooltip.py`](./tooltip.py) draws the box with stats next to the selected unit or building, and the keybinds menu.

Think of these like Unity scripts or Godot nodes.