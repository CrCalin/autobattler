import random

from arcade import LBWH, MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, Sprite, SpriteList, draw_rect_filled, key, load_texture
from arcade.gui import UIAnchorLayout, UIBoxLayout, UIFlatButton, UILabel, UIOnClickEvent
from websockets import ConnectionClosed

from client import scenes, sounds
from client.constants import GAME_HEIGHT, GAME_WIDTH, KEYBINDS, INACTIVE_AREA_TINT
from client.scenes.combat_playback import CombatPlayback
from client.scenes.game_objects.battlefield import BUILDING_SLOT_SIZE, Battlefield
from client.scenes.game_objects.board import TILE_SIZE, Board
from client.scenes.game_objects.match_hud import MatchHUD, PreparationControl
from client.scenes.game_objects.preparation import Preparation
from client.scenes.game_objects.shops import ShopItem, Shops, UNAFFORDABLE_SHOP_TINT
from client.scenes.game_objects.tooltip import Tooltip
from client.scenes.game_objects.upgrade_panel import UpgradePanel
from client.sounds import Sound
from client.ui_helpers import tree_from_dict
from shared.game.building import BUILDING_TYPES, BuildingKind
from shared.game.geometry import Position, Tile
from shared.game.player_action import (
    ActionRejection, PlaceBuildingAction, PlaceUnitAction, PreparationAction, SellBuildingAction, SellUnitAction,
    UpgradeBuildingAction, UpgradeUnitAction,
)
from shared.game.player_state import PlayerState, Resource
from shared.game.units import UNIT_TYPES
from shared.game.units.unit import Unit, UnitType
from shared.network import DisconnectEvent, Event, OpponentLeftEvent, ReadyEvent, ReadyResultEvent, RoundOutcome, RoundResultEvent

_SHOP_HOTKEYS = {
    key.KEY_1: UnitType.FIGHTER, key.NUM_1: UnitType.FIGHTER,
    key.KEY_2: UnitType.TANK, key.NUM_2: UnitType.TANK,
    key.KEY_3: UnitType.MAGE, key.NUM_3: UnitType.MAGE,
    key.KEY_4: UnitType.RANGER, key.NUM_4: UnitType.RANGER,
    key.KEY_5: BuildingKind.BANK, key.NUM_5: BuildingKind.BANK,
    key.KEY_6: BuildingKind.MINE, key.NUM_6: BuildingKind.MINE,
    key.KEY_7: BuildingKind.MILL, key.NUM_7: BuildingKind.MILL,
}

_SHAKE_SIZE = 3 # in pixels


def _readable(name: str) -> str:
    return name.replace("_", " ")


class GameScene(scenes.Scene):
    # Setup

    def _init_game(self) -> None:
        self._preparation = Preparation()
        self._round_number = 1
        self._playback: CombatPlayback | None = None
        self._ready_pending = False
        self._match_finished = False
        self._opponent_left = False

        self._selected_item: ShopItem | None = None
        self._selected_unit: Unit | None = None
        self._selected_building_slot: int | None = None
        self._selling = False
        self._showing_keybinds = False

        # Game objects
        self._background = SpriteList[Sprite]()
        self._battlefield = Battlefield(self._background)
        resource_icons = {
            Resource.GOLD: load_texture("client/assets/coin.png"),
            Resource.WOOD: load_texture("client/assets/wood.png"),
            Resource.IRON: load_texture("client/assets/iron.png"),
            Resource.GEMS: load_texture("client/assets/gem.png"),
        }
        self._shops = Shops(self._background, resource_icons)
        self._upgrade_panel = UpgradePanel(self._shops.upgrade_area, resource_icons)
        self._hud = MatchHUD(self._background, self._shops.buy_menu, self._battlefield.side_width, resource_icons)
        self._tooltip = Tooltip()

    # Recording actions

    def _record_action(self, action: PreparationAction) -> bool:
        """Apply the action locally. Returns False (and shows why) if it was rejected."""
        reason = self._preparation.record(action)
        if reason is not None:
            self._show_action_rejection(reason)
            return False
        self._hud.set_status("")
        self._refresh_sprites()
        sounds.play(Sound.BUY) # also for selling, since that's money too
        return True

    def _show_action_rejection(self, reason: ActionRejection) -> None:
        self._reset_action_selection()
        self._hud.set_status(reason.value)

    def _refresh_sprites(self) -> None:
        state = self._preparation.state
        self._battlefield.refresh_units(state.player(0).units, state.player(1).units)

    @staticmethod
    def _describe_action(action: PreparationAction) -> str:
        match action:
            case PlaceUnitAction(unit_type=unit_type):
                return f"placed {unit_type.name.lower()}"
            case SellUnitAction():
                return "sold unit"
            case UpgradeUnitAction(upgrade=upgrade):
                return f"upgraded {_readable(upgrade.value)}"
            case PlaceBuildingAction(kind=kind):
                return f"placed {_readable(kind.value)}"
            case SellBuildingAction():
                return "sold building"
            case UpgradeBuildingAction(upgrade=upgrade):
                return f"upgraded {_readable(upgrade.value)}"
            case _:
                raise ValueError(f"Unknown action type: {action}")

    # Selection

    def _reset_action_selection(self, *, clear_status: bool = False) -> None:
        self._selected_item = None
        self._selected_unit = None
        self._selected_building_slot = None
        self._selling = False
        self._upgrade_panel.clear()
        if clear_status:
            self._hud.set_status("")

    def _select_unit(self, unit: Unit) -> None:
        self._selected_building_slot = None
        self._selected_unit = unit
        self._upgrade_panel.show(f"{unit.unit_type.name.title()} Lv. {unit.level}", unit.available_upgrades())

    def _select_building(self, slot: int) -> None:
        self._selected_unit = None
        self._selected_building_slot = slot
        building = self._preparation.player.buildings[slot]
        self._upgrade_panel.show(f"{building.KIND.name.title()} Lv. {building.level}", building.available_upgrades())

    def _select_shop_item(self, item: ShopItem) -> None:
        if item is self._selected_item: # picking the same item again drops it
            self._reset_action_selection()
            return

        reason = self._shops.rejection_for(item, self._preparation.state)
        if reason is not None:
            self._show_action_rejection(reason)
            return

        self._reset_action_selection()
        self._selected_item = item
        if isinstance(item, UnitType):
            self._upgrade_panel.show_description(item.name.title(), UNIT_TYPES[item].DESCRIPTION)
        if isinstance(item, BuildingKind):
            self._upgrade_panel.show_description(item.name.title(), BUILDING_TYPES[item].DESCRIPTION)

    # Undo, Sell and Ready (from the buttons or the keyboard)

    def _undo(self) -> None:
        if self._preparation.undo():
            self._refresh_sprites()
            self._reset_action_selection(clear_status=True)

    def _toggle_selling(self) -> None:
        player = self._preparation.player
        if player.units or player.buildings:
            selling = not self._selling
            self._reset_action_selection()
            self._selling = selling

    def _toggle_keybinds(self) -> None:
        self._showing_keybinds = not self._showing_keybinds

    def _is_online(self) -> bool:
        """Offline games (the debug shortcut on the login screen) have no Ready button."""
        return self._game.username is not None

    # Input

    def _can_edit(self) -> bool:
        """The player can only change their side before they press Ready."""
        return not (self._match_finished or self._ready_pending or self._preparation.player.ready)

    def on_key_press(self, symbol: int, modifiers: int) -> None:
        if symbol == key.H:
            self._toggle_keybinds()
            return
        if not self._can_edit():
            return

        match symbol:
            case key.ESCAPE:
                self._reset_action_selection()
            case key.Z if modifiers & key.MOD_ACCEL:  # Ctrl+Z (Cmd+Z on a Mac)
                self._undo()
            case key.S:
                self._toggle_selling()
            case key.ENTER | key.NUM_ENTER if self._is_online():
                self._submit_ready()
            case _ if symbol in _SHOP_HOTKEYS:
                self._select_shop_item(_SHOP_HOTKEYS[symbol])

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int) -> None:
        world_x, world_y, _ = self._camera.unproject((x, y))
        position = Position(world_x, world_y)

        # Keybinds menu can be shown in any stage
        if button == MOUSE_BUTTON_LEFT:
            control = self._hud.control_at(position, online=self._is_online())
            if control is PreparationControl.KEYBINDS:
                self._toggle_keybinds()
                return

        if not self._can_edit():
            return
        if button == MOUSE_BUTTON_RIGHT:
            self._reset_action_selection()
            return
        if button != MOUSE_BUTTON_LEFT:
            return

        if self._try_press_control(position) or self._try_select_shop_item(position):
            return
        if self._selling:
            self._sell_at(position)
            return
        if self._try_upgrade_at(position) or self._try_place_building_at(position):
            return

        slot = self._battlefield.friendly_building_slot_at(position)
        if slot is not None:
            self._handle_building_slot_click(slot)
        else:
            self._handle_unit_tile_click(self._battlefield.friendly_tile_at(position))

    def _try_press_control(self, position: Position) -> bool:
        """The Ready, Undo and Sell buttons."""
        control = self._hud.control_at(position, online=self._is_online())
        match control:
            case PreparationControl.READY:
                self._submit_ready()
            case PreparationControl.UNDO:
                self._undo()
            case PreparationControl.SELL:
                self._toggle_selling()
        return control is not None

    def _try_select_shop_item(self, position: Position) -> bool:
        item = self._shops.item_at(position)
        if item is None:
            return False
        self._select_shop_item(item)
        return True

    def _sell_at(self, position: Position) -> None:
        slot = self._battlefield.friendly_building_slot_at(position)
        tile = self._battlefield.friendly_tile_at(position)
        if slot is not None:
            action = SellBuildingAction(slot)
        elif tile is not None:
            action = SellUnitAction(tile)
        else:
            self._show_action_rejection(ActionRejection.OUTSIDE_TERRITORY)
            return

        if self._record_action(action):
            self._reset_action_selection()

    def _try_upgrade_at(self, position: Position) -> bool:
        return self._try_upgrade_unit_at(position) or self._try_upgrade_building_at(position)

    def _try_upgrade_unit_at(self, position: Position) -> bool:
        unit = self._selected_unit
        if unit is None:
            return False
        upgrade_id = self._upgrade_panel.upgrade_at(position)
        if upgrade_id is None:
            return False

        upgrade = unit.available_upgrades()[upgrade_id]
        if self._preparation.player.can_afford(upgrade.cost):
            if self._record_action(UpgradeUnitAction(unit.get_board_tile(), upgrade_id)):
                self._select_unit(unit)  # refresh the panel with the next upgrades
        return True

    def _try_upgrade_building_at(self, position: Position) -> bool:
        slot = self._selected_building_slot
        if slot is None:
            return False
        upgrade_id = self._upgrade_panel.upgrade_at(position)
        if upgrade_id is None:
            return False

        upgrade = self._preparation.player.buildings[slot].available_upgrades()[upgrade_id]
        if self._preparation.player.can_afford(upgrade.cost):
            if self._record_action(UpgradeBuildingAction(slot, upgrade_id)):
                self._select_building(slot)  # refresh the panel with the next upgrades
        return True

    def _try_place_building_at(self, position: Position) -> bool:
        kind = self._selected_item
        if not isinstance(kind, BuildingKind):
            return False

        slot = self._battlefield.friendly_building_slot_at(position)
        if slot is None or self._record_action(PlaceBuildingAction(slot, kind)):
            self._reset_action_selection()
        return True

    def _handle_building_slot_click(self, slot: int) -> None:
        already_selected = slot == self._selected_building_slot
        if self._selected_item is None and slot in self._preparation.player.buildings and not already_selected:
            self._select_building(slot)
        else:
            self._reset_action_selection()

    def _handle_unit_tile_click(self, tile: Tile | None) -> None:
        if tile is None:
            self._reset_action_selection()
        elif isinstance(self._selected_item, UnitType):
            if self._record_action(PlaceUnitAction(tile, self._selected_item)):
                self._reset_action_selection()
        elif self._selected_item is None:
            unit = self._preparation.state.board.unit_at(tile)
            if unit is None or unit is self._selected_unit: # clicking the same unit again deselects it
                self._reset_action_selection()
            else:
                self._select_unit(unit)

    # Round flow: Ready -> server result -> combat playback -> next round

    def _submit_ready(self) -> None:
        conn = self._game.conn
        if conn is None:
            self._game.attempt_reconnection()
            return
        try:
            conn.send(ReadyEvent(list(self._preparation.actions), self._round_number))
        except ConnectionClosed:
            self._game.default_network_event_handler(DisconnectEvent())
            return
        self._reset_action_selection(clear_status=True)
        self._ready_pending = True
        self._hud.set_ready_label("Sending")

    def on_update(self, delta_time: float) -> None:
        if self._match_finished or self._game.username is None:
            return
        conn = self._game.conn
        if conn is None:
            self._game.attempt_reconnection()
            return
        for event in conn.poll():
            self._handle_network_event(event)
        self._advance_playback(delta_time)
        self._shake_camera(self._playback.shake_strength() if self._playback is not None else 0.0)

    def _shake_camera(self, strength: float) -> None:
        """Move the camera randomly around the center. A strength of 0 puts it back."""
        size = _SHAKE_SIZE * strength
        self._camera.position = (
            GAME_WIDTH / 2 + random.uniform(-size, size),
            GAME_HEIGHT / 2 + random.uniform(-size, size),
        )

    def on_hide_view(self) -> None:
        super().on_hide_view()
        self._shake_camera(0.0) # reset the camera after every scene

    def _handle_network_event(self, event: Event) -> None:
        if isinstance(event, (ReadyResultEvent, RoundResultEvent)) and event.round_number != self._round_number:
            raise RuntimeError(f"Received result for round {event.round_number}, expected {self._round_number}")

        match event:
            case ReadyResultEvent():
                self._handle_ready_result(event)
            case RoundResultEvent():
                self._handle_round_result(event)
            case OpponentLeftEvent():
                self._opponent_left = True
            case _:
                self._game.default_network_event_handler(event)

    def _handle_ready_result(self, event: ReadyResultEvent) -> None:
        """The server accepted our actions, or rejected one of them."""
        if not self._ready_pending:
            raise RuntimeError("Received a Ready result without a pending submission")
        self._ready_pending = False

        index = event.invalid_action_index
        if index is None:
            self._preparation.player.ready = True
            self._hud.set_ready_label("Ready!")
            return

        if event.reason is None:
            raise RuntimeError(f"Server rejected action {index} without a reason")
        if not 0 <= index < len(self._preparation.actions):
            raise RuntimeError(f"Server rejected action {index}, which was not submitted")

        # Keep every action before the rejected one, so the player can try again.
        action = self._describe_action(self._preparation.actions[index])
        self._preparation.restore_action_prefix(index)
        self._refresh_sprites()
        self._hud.set_ready_label("Ready")
        self._hud.set_status(f"{action}: {event.reason.value}")

    def _handle_round_result(self, event: RoundResultEvent) -> None:
        """Both players are ready and the server has simulated combat: start the playback."""
        if not self._ready_pending and not self._preparation.player.ready:
            raise RuntimeError("Received a round result before submitting Ready")
        if self._playback is not None:
            raise RuntimeError(f"Received a second result for round {event.round_number}")
        self._playback = CombatPlayback(event)
        self._hud.set_ready_label("Combat")

    def _advance_playback(self, delta_time: float) -> None:
        if self._playback is None:
            if self._opponent_left: # if they leave during a fight, its playback finishes first
                self._show_match_result(RoundOutcome.WIN, "Your opponent left")
            return

        finished = self._playback.update(delta_time)
        mismatch_tick = self._playback.mismatch_tick
        if not finished:
            if mismatch_tick is not None:
                self._hud.set_status(f"Desync at tick {mismatch_tick}")
            return

        result = self._playback.result
        if result.castle_health == 0 or result.enemy_castle_health == 0:
            self._preparation.player.castle_health = result.castle_health
            self._preparation.state.player(1).castle_health = result.enemy_castle_health
            self._show_match_result(result.outcome)
            return

        self._start_next_round(result)
        self._show_round_summary(result, mismatch_tick)

    def _start_next_round(self, result: RoundResultEvent) -> None:
        self._playback = None
        self._round_number += 1
        self._ready_pending = False
        self._preparation.begin_round(result)
        self._refresh_sprites()
        self._reset_action_selection()
        self._hud.set_ready_label("Ready")

    def _show_round_summary(self, result: RoundResultEvent, mismatch_tick: int | None) -> None:
        lines = [f"Round {result.round_number}: {result.outcome.value.capitalize()}"]
        if result.castle_damage:
            castle = "Enemy castle" if result.outcome is RoundOutcome.WIN else "Your castle"
            lines.append(f"{castle}: -{result.castle_damage} HP")
        dismissed = result.dismissed_units[result.player_index]
        if dismissed:
            lines.append(f"Upkeep: {len(dismissed)} dismissed")
        if mismatch_tick is not None:
            lines.append(f"Desync at tick {mismatch_tick}")
        self._hud.set_status("\n".join(lines))

    def _show_match_result(self, outcome: RoundOutcome, reason: str = "") -> None:
        self._match_finished = True
        title = "Victory" if outcome is RoundOutcome.WIN else "Defeat"
        sounds.play(Sound.VICTORY if outcome is RoundOutcome.WIN else Sound.DEFEAT)
        menu_button = UIFlatButton(text="Main Menu", width=180, height=44)
        menu_button.push_handlers(on_click=self._on_main_menu_click)

        layout = UIBoxLayout(vertical=True, space_between=16)
        anchor = UIAnchorLayout()
        tree_from_dict({
            anchor: {
                layout: {
                    UILabel(text=title, font_name="Tiny5", font_size=72): None,
                    UILabel(text=reason, font_name="Tiny5", font_size=24): None,
                    menu_button: None,
                }
            }
        })
        self.ui.add(anchor)

    def _on_main_menu_click(self, _: UIOnClickEvent) -> None:
        self._game.set_scene(scenes.MainMenuScene())

    # Drawing

    def _draw_scene(self) -> None:
        player = self._preparation.player

        # Board, buildings, shops and resources
        self._background.draw(pixelated=True)
        self._draw_castle_health()
        self._draw_buildings()
        self._shops.draw(self._preparation.state)
        self._hud.draw_resource_balances(player)

        # Units and the current selection
        self._draw_units()
        if self._playback is None:
            self._battlefield.draw_opponent_preview_overlay()
        self._draw_selection()
        self._hud.draw_controls_button()
        self._draw_keybinds_menu()

        # Bottom panel
        self._upgrade_panel.draw(player, UNAFFORDABLE_SHOP_TINT)
        self._draw_preparation_controls(player)
        if self._playback is not None and not self._match_finished:
            draw_rect_filled(LBWH(0, 0, GAME_WIDTH, self._shops.buy_menu.height), INACTIVE_AREA_TINT)

        # Status text, and the dark overlay behind the Victory/Defeat screen
        self._hud.draw_status()
        if self._match_finished:
            draw_rect_filled(LBWH(0, 0, GAME_WIDTH, GAME_HEIGHT), (0, 0, 0, 185))

    def _draw_castle_health(self) -> None:
        friendly_health = self._preparation.player.castle_health
        enemy_health = self._preparation.state.player(1).castle_health
        if self._playback is not None and self._playback.castle_hit_started is not None:
            result = self._playback.result
            damage = self._playback.castle_damage_shown()
            if damage == result.castle_damage:
                friendly_health = result.castle_health
                enemy_health = result.enemy_castle_health
            elif result.outcome is RoundOutcome.WIN: # These are just in case of a desync
                enemy_health = max(result.enemy_castle_health, enemy_health - damage)
            else:
                friendly_health = max(result.castle_health, friendly_health - damage)
        self._hud.draw_castle_health(friendly_health, enemy_health)

    def _draw_buildings(self) -> None:
        if self._playback is None:
            state = self._preparation.state
            friendly = state.player(0).buildings
            enemy = state.player(1).buildings
        else:
            result = self._playback.result
            friendly = self._playback.buildings[result.player_index]
            enemy = self._playback.buildings[1 - result.player_index]
        self._battlefield.draw_buildings(friendly, enemy)

    def _draw_units(self) -> None:
        if self._playback is None:
            self._battlefield.draw_units()
        else:
            self._playback.draw(*self._hud.castle_centers())

    def _draw_selection(self) -> None:
        if self._selected_item is not None:
            if isinstance(self._selected_item, UnitType):
                self._battlefield.draw_placement_unit_overlay()
            else:
                self._battlefield.draw_placement_building_overlay()
            self._shops.highlight(self._selected_item)
        elif self._selling:
            self._battlefield.draw_sell_overlay()
        elif self._selected_unit is not None:
            self._battlefield.highlight_unit(self._selected_unit)
            center = Board.tile_to_position(self._selected_unit.get_board_tile())
            self._tooltip.draw(self._selected_unit.stat_lines(), center, TILE_SIZE)
        elif self._selected_building_slot is not None:
            self._battlefield.highlight_building_slot(self._selected_building_slot)
            building = self._preparation.player.buildings[self._selected_building_slot]
            center = self._battlefield.get_slot_position(self._selected_building_slot)
            self._tooltip.draw(building.stat_lines(), center, BUILDING_SLOT_SIZE)

    def _draw_keybinds_menu(self) -> None:
        if self._showing_keybinds:
            self._tooltip.draw(KEYBINDS, self._hud.controls_button_center, self._hud.controls_button_size, below=True)
            self._hud.highlight_controls_button()

    def _draw_preparation_controls(self, player: PlayerState) -> None:
        editing = not self._ready_pending and not player.ready
        self._hud.draw_controls(
            can_undo=editing and bool(self._preparation.actions),
            can_sell=editing and bool(player.units or player.buildings),
            selling=self._selling,
            online=self._is_online(),
        )
