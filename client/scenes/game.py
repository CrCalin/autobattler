from arcade import LBWH, MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, Sprite, SpriteList, draw_rect_filled, load_texture
from arcade.gui import UIAnchorLayout, UIBoxLayout, UIFlatButton, UILabel, UIOnClickEvent
from websockets import ConnectionClosed

from client.constants import GAME_HEIGHT, GAME_WIDTH, INACTIVE_AREA_TINT
from client import scenes
from client.scenes.combat_playback import CombatPlayback
from client.scenes.game_objects.battlefield import Battlefield
from client.scenes.game_objects.match_hud import MatchHUD, PreparationControl
from client.scenes.game_objects.preparation import Preparation
from client.scenes.game_objects.shops import ShopItem, Shops, UNAFFORDABLE_SHOP_TINT
from client.scenes.game_objects.upgrade_panel import UpgradePanel
from client.scenes.game_objects.units.tooltip import UnitTooltip
from client.ui_helpers import tree_from_dict
from shared.game.building import BuildingKind
from shared.game.player_action import (
    ActionRejection, PlaceBuildingAction, PlaceUnitAction, PreparationAction, SellBuildingAction, SellUnitAction,
    UpgradeBuildingAction, UpgradeUnitAction,
)
from shared.game.player_state import PlayerState, Resource
from shared.game.units import UNIT_TYPES
from shared.game.units.unit import Unit, UnitType
from shared.network import DisconnectEvent, Event, ReadyEvent, ReadyResultEvent, RoundOutcome, RoundResultEvent


class GameScene(scenes.Scene):
    def _init_game(self) -> None:
        self._selected_item: ShopItem | None = None
        self._selected_unit: Unit | None = None
        self._unit_tooltip = UnitTooltip()
        self._selling = False
        self._preparation = Preparation()
        self._round_number = 1
        self._playback: CombatPlayback | None = None
        self._ready_pending = False
        self._match_finished = False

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

    def _refresh_sprites(self) -> None:
        state = self._preparation.state
        self._battlefield.refresh_units(state.player(0).units, state.player(1).units)

    def _record_action(self, action: PreparationAction) -> bool:
        reason = self._preparation.record(action)
        if reason is not None:
            self._show_action_rejection(reason)
            return False
        self._hud.set_status("")
        self._refresh_sprites()
        return True

    @staticmethod
    def _describe_action(action: PreparationAction) -> str:
        match action:
            case PlaceUnitAction(unit_type=unit_type):
                return f"placed {unit_type.name.lower()}"
            case SellUnitAction():
                return f"sold unit"
            case UpgradeUnitAction(upgrade=upgrade):
                return f"upgraded {upgrade.value.replace('_', ' ')}"
            case PlaceBuildingAction(kind=kind):
                return f"placed {kind.value.replace('_', ' ') if kind is not None else 'building'}"
            case SellBuildingAction():
                return "sold building"
            case UpgradeBuildingAction(kind=kind):
                return f"upgraded {kind.value.replace('_', ' ') if kind is not None else 'building'}"

    def _reset_action_selection(self, *, clear_status: bool = False) -> None:
        self._selected_item = None
        self._selected_unit = None
        self._upgrade_panel.clear()
        self._selling = False
        if clear_status:
            self._hud.set_status("")

    def _show_action_rejection(self, reason: ActionRejection) -> None:
        self._reset_action_selection()
        self._hud.set_status(reason.value)

    def _select_unit(self, unit: Unit) -> None:
        self._selected_unit = unit
        self._upgrade_panel.show(f"{unit.unit_type.name.title()} Lv. {unit.level}", unit.available_upgrades())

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
            self._handle_round_event(event)
        self._advance_playback(delta_time)

    def _handle_round_event(self, event: Event) -> None:
        if isinstance(event, (ReadyResultEvent, RoundResultEvent)) and event.round_number != self._round_number:
            raise RuntimeError(f"Received result for round {event.round_number}, expected {self._round_number}")
        if isinstance(event, ReadyResultEvent):
            self._handle_ready_result(event)
        elif isinstance(event, RoundResultEvent):
            if not self._ready_pending and not self._preparation.player.ready:
                raise RuntimeError("Received a round result before submitting Ready")
            if self._playback is not None:
                raise RuntimeError(f"Received a second result for round {event.round_number}")
            self._playback = CombatPlayback(event)
            self._hud.set_ready_label("Combat")
        else:
            self._game.default_network_event_handler(event)

    def _handle_ready_result(self, event: ReadyResultEvent) -> None:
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
        action = self._describe_action(self._preparation.actions[index])
        self._preparation.restore_action_prefix(index)
        self._refresh_sprites()
        self._hud.set_ready_label("Ready")
        self._hud.set_status(f"{action}: {event.reason.value}")

    def _advance_playback(self, delta_time: float) -> None:
        if self._playback is None:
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
        summary = f"Round {result.round_number}: {result.outcome.value.capitalize()}"
        if result.castle_damage:
            castle = "Enemy castle" if result.outcome is RoundOutcome.WIN else "Your castle"
            summary += f"\n{castle}: -{result.castle_damage} HP"
        dismissed = result.dismissed_units[result.player_index]
        if dismissed:
            summary += f"\nUpkeep: {len(dismissed)} dismissed"
        if mismatch_tick is not None:
            summary += f"\nDesync at tick {mismatch_tick}"
        self._hud.set_status(summary)

    def _show_match_result(self, outcome: RoundOutcome) -> None:
        self._match_finished = True
        title = "Victory" if outcome is RoundOutcome.WIN else "Defeat"
        menu_button = UIFlatButton(text="Main Menu", width=180, height=44)
        menu_button.push_handlers(on_click=self._on_main_menu_click)

        layout = UIBoxLayout(vertical=True, space_between=16)
        anchor = UIAnchorLayout()
        tree_from_dict({
            anchor: {
                layout: {
                    UILabel(text=title, font_name="Tiny5", font_size=72): None,
                    menu_button: None,
                }
            }
        })
        self.ui.add(anchor)

    def _on_main_menu_click(self, _: UIOnClickEvent) -> None:
        self._game.set_scene(scenes.MainMenuScene())

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int) -> None:
        if self._match_finished or self._ready_pending or self._preparation.player.ready:
            return
        if button == MOUSE_BUTTON_RIGHT:
            self._reset_action_selection()
            return
        if button != MOUSE_BUTTON_LEFT:
            return

        world_x, world_y, _ = self._camera.unproject((x, y))
        point = (world_x, world_y)
        if self._handle_control_click(point) or self._select_shop_slot(point):
            return
        if self._selling:
            self._sell_at(point)
            return
        if self._try_upgrade_at(point) or self._try_place_building_at(point):
            return
        self._handle_unit_tile_click(self._battlefield.friendly_cell_at(point))

    def _handle_control_click(self, point: tuple[float, float]) -> bool:
        control = self._hud.control_at(point, online=self._game.username is not None)
        if control is PreparationControl.READY:
            self._submit_ready()
        elif control is PreparationControl.UNDO:
            if self._preparation.undo():
                self._refresh_sprites()
                self._reset_action_selection(clear_status=True)
        elif control is PreparationControl.SELL:
            player = self._preparation.player
            if player.units or player.buildings:
                selling = not self._selling
                self._reset_action_selection()
                self._selling = selling
        return control is not None

    def _select_shop_slot(self, point: tuple[float, float]) -> bool:
        item = self._shops.item_at(point)
        if item is None:
            return False
        reason = self._shops.rejection_for(item, self._preparation.state)
        if reason is not None:
            self._show_action_rejection(reason)
        else:
            self._reset_action_selection()
            self._selected_item = item
            if isinstance(item, UnitType):
                unit_class = UNIT_TYPES[item]
                self._upgrade_panel.show_description(item.name.title(), unit_class.DESCRIPTION)
        return True

    def _sell_at(self, point: tuple[float, float]) -> None:
        index = self._battlefield.friendly_building_slot_at(point)
        if index is not None:
            action = SellBuildingAction(index)
        else:
            cell = self._battlefield.friendly_cell_at(point)
            if cell is None:
                self._show_action_rejection(ActionRejection.OUTSIDE_TERRITORY)
                return
            action = SellUnitAction(cell)
        if self._record_action(action):
            self._reset_action_selection()

    def _try_upgrade_at(self, point: tuple[float, float]) -> bool:
        selected_unit = self._selected_unit
        if selected_unit is None:
            return False
        upgrade_id = self._upgrade_panel.upgrade_at(point)
        if upgrade_id is None:
            return False
        upgrade = selected_unit.available_upgrades()[upgrade_id]
        if self._preparation.player.can_afford(upgrade.cost):
            if self._record_action(UpgradeUnitAction(selected_unit.get_board_position(), upgrade_id)):
                self._select_unit(selected_unit)
        return True

    def _try_place_building_at(self, point: tuple[float, float]) -> bool:
        kind = self._selected_item
        if not isinstance(kind, BuildingKind):
            return False
        index = self._battlefield.friendly_building_slot_at(point)
        if index is None or self._record_action(PlaceBuildingAction(index, kind)):
            self._reset_action_selection()
        return True

    def _handle_unit_tile_click(self, cell: tuple[int, int] | None) -> None:
        if cell is None:
            self._reset_action_selection()
            return
        if self._selected_item is None:
            unit = self._preparation.state.board.unit_at(cell)
            if unit is None:
                self._reset_action_selection()
            else:
                self._select_unit(unit)
            return
        if isinstance(self._selected_item, UnitType):
            if self._record_action(PlaceUnitAction(cell, self._selected_item)):
                self._reset_action_selection()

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
            friendly = state.player(0).building_kinds
            enemy = state.player(1).building_kinds
        else:
            result = self._playback.result
            friendly = result.buildings[result.player_index]
            enemy = result.buildings[1 - result.player_index]
        self._battlefield.draw_buildings(friendly, enemy)

    def _draw_scene(self) -> None:
        self._background.draw(pixelated=True)
        player = self._preparation.player
        self._shops.dim_unavailable_units(self._preparation.state)
        self._draw_castle_health()
        self._draw_buildings()
        self._shops.draw_building_shop(player)
        self._hud.draw_resource_balances(player)
        self._draw_units()
        if self._playback is None:
            self._battlefield.draw_opponent_preview_overlay()
        self._draw_selection()
        self._shops.draw_unit_prices()
        self._upgrade_panel.draw(player, UNAFFORDABLE_SHOP_TINT)
        self._draw_preparation_controls(player)
        if self._playback is not None and not self._match_finished:
            draw_rect_filled(LBWH(0, 0, GAME_WIDTH, self._shops.buy_menu.height), INACTIVE_AREA_TINT)
        self._hud.draw_status()
        if self._match_finished:
            draw_rect_filled(LBWH(0, 0, GAME_WIDTH, GAME_HEIGHT), (0, 0, 0, 185))

    def _draw_units(self) -> None:
        if self._playback is None:
            self._battlefield.draw_units()
        else:
            self._playback.draw(*self._hud.castle_centers())

    def _draw_selection(self) -> None:
        if self._selected_item is not None:
            if isinstance(self._selected_item, UnitType):
                self._battlefield.draw_placement_unit_overlay()
                self._shops.highlight(self._selected_item)
            elif isinstance(self._selected_item, BuildingKind):
                self._battlefield.draw_placement_building_overlay()
                self._shops.highlight(self._selected_item)
        elif self._selling:
            self._battlefield.draw_sell_overlay()
        elif self._selected_unit is not None:
            self._battlefield.highlight_unit(self._selected_unit)
            self._unit_tooltip.draw(self._selected_unit)

    def _draw_preparation_controls(self, player: PlayerState) -> None:
        editing = not self._ready_pending and not player.ready
        self._hud.draw_controls(
            can_undo=editing and bool(self._preparation.actions),
            can_sell=editing and bool(player.units or player.buildings),
            selling=self._selling,
            online=self._game.username is not None,
        )
