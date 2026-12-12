# Game logic

Implementation of the actual game logic. Independant from networking, UI, or anything of the sort.

Tick based, so simulation can be done either in real-time, or all in one go.

- [`game_state.py`](./game_state.py) applies the players' actions, simulates combat, and handles income and upkeep.
- [`units/`](./units/README.md) and [`building.py`](./building.py) define the units and buildings. Both inherit from `Upgradable` in [`upgrade.py`](./upgrade.py), which handles the upgrade trees.
- [`geometry.py`](./geometry.py) defines `Tile` (a place on the board) and `Position` (a place on the screen).