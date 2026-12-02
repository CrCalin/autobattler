import math
from copy import deepcopy

from arcade import (
    LBWH, MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, Sprite, SpriteList, Text, XYWH, color,
    draw_rect_filled, draw_rect_outline, draw_texture_rect, load_texture,
)
from arcade.gui import UIAnchorLayout, UIBoxLayout, UIFlatButton, UILabel, UIOnClickEvent
from arcade.types import Rect
from websockets import ConnectionClosed

from client.constants import GAME_HEIGHT, GAME_WIDTH
from client import scenes
from client.scenes.combat_playback import CombatPlayback, ENEMY_OUTLINE, FRIENDLY_OUTLINE
from client.scenes.game_objects.board import BOARD_CELLS_SIZE_X, BOARD_CELLS_SIZE_Y, BOARD_HEIGHT, BOARD_WIDTH, Board
from client.scenes.game_objects.units.unit_sprite import UnitSprite
from client.scenes.game_objects.upgrade_panel import UpgradePanel
from client.ui_helpers import tree_from_dict
from shared.game.building import BUILDING_TYPES, BuildingKind
from shared.game.constants import BOARD_SIZE_X, BOARD_SIZE_Y, BUILDING_COLUMNS, BUILDING_ROWS, CASTLE_MAX_HEALTH
from shared.game.game_state import GameState
from shared.game.player_action import (
    ActionRejection, PlaceBuildingAction, PlaceUnitAction, PreparationAction, SellBuildingAction, SellUnitAction,
    UpgradeBuildingAction, UpgradeUnitAction,
)
from shared.game.player_state import PlayerState, Resource
from shared.game.units import UNIT_TYPES
from shared.game.units.unit import Unit, UnitType
from shared.network import DisconnectEvent, Event, ReadyEvent, ReadyResultEvent, RoundOutcome, RoundResultEvent
from shared.utils import clamp

_BUILDING_SLOT_SIZE = 40
_BUILDING_ICON_SIZE = 32
_UNAFFORDABLE_SHOP_TINT = (32, 32, 32, 150)


class GameScene(scenes.Scene):
    def _init_game(self) -> None:
        self._selected_slot: Rect | None = None
        self._selected_unit: Unit | None = None
        self._selling = False
        self._preparation_start = GameState()
        self._game_state = deepcopy(self._preparation_start)
        self._player_actions: list[PreparationAction] = []
        self._round_number = 1
        self._playback: CombatPlayback | None = None
        self._unit_sprites = SpriteList[UnitSprite]()
        self._ready_pending = False
        self._match_finished = False

        self._background: SpriteList[Sprite] = SpriteList()
        self._init_battlefield()
        buy_menu_sprite = self._init_unit_shop()
        self._init_building_shop(buy_menu_sprite)
        self._load_resource_icons()
        self._init_upgrade_panel(buy_menu_sprite)
        self._init_resource_panel(buy_menu_sprite)

    def _init_battlefield(self) -> None:
        board = Board()
        board_start_x = GAME_WIDTH / 2 - BOARD_WIDTH / 2
        board_end_y = GAME_HEIGHT - BOARD_HEIGHT
        grid_margin = int((board_start_x - BUILDING_COLUMNS * _BUILDING_SLOT_SIZE) / 2)
        grid_bottom = board_end_y + 1
        self._init_castle_health(board_start_x)
        self._init_building_slots(grid_margin, grid_bottom)
        self._init_placement_overlays(board_start_x, board_end_y, board.center_x)
        self._add_battlefield_art(board, grid_margin, grid_bottom)

    def _init_castle_health(self, board_start_x: float) -> None:
        # Castle UI is stored in local display order, friendly then enemy.
        castle_sides = (0, GAME_WIDTH - board_start_x)
        self._castle_health_backgrounds = [LBWH(x + 4, GAME_HEIGHT - 30, board_start_x - 8, 25) for x in castle_sides]
        self._castle_health_bars = [LBWH(x + 8, GAME_HEIGHT - 17, board_start_x - 16, 8) for x in castle_sides]
        self._castle_health_labels = [
            Text("", bar.center_x, bar.bottom - 7, font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center")
            for bar in self._castle_health_bars
        ]

    def _init_building_slots(self, grid_margin: int, grid_bottom: float) -> None:
        friendly_slots = [
            LBWH(
                grid_margin + column * _BUILDING_SLOT_SIZE,
                grid_bottom + row * _BUILDING_SLOT_SIZE,
                _BUILDING_SLOT_SIZE, _BUILDING_SLOT_SIZE,
            )
            for row in reversed(range(BUILDING_ROWS))
            for column in range(BUILDING_COLUMNS)
        ]
        enemy_slots = [LBWH(GAME_WIDTH - slot.right, slot.bottom, slot.width, slot.height) for slot in friendly_slots]
        self._building_slots = [friendly_slots, enemy_slots]

    def _init_placement_overlays(self, board_start_x: float, board_end_y: float, board_center_x: float) -> None:
        self._board_area = LBWH(board_start_x, board_end_y, BOARD_WIDTH, BOARD_HEIGHT)
        self._enemy_field = LBWH(board_center_x, board_end_y, BOARD_WIDTH / 2, BOARD_HEIGHT)
        self._player_building_area = LBWH(0, board_end_y + 1, board_start_x, BUILDING_ROWS * _BUILDING_SLOT_SIZE)
        self._enemy_building_area = LBWH(
            self._enemy_field.right, board_end_y + 1,
            GAME_WIDTH - self._enemy_field.right, BUILDING_ROWS * _BUILDING_SLOT_SIZE,
        )

    def _add_battlefield_art(self, board: Board, grid_margin: int, grid_bottom: float) -> None:
        side_center_x = self._board_area.left / 2
        self._background.append(Sprite("client/assets/background1.png", center_x=side_center_x, center_y=board.center_y))
        self._background.append(Sprite("client/assets/background2.png", center_x=GAME_WIDTH - side_center_x, center_y=board.center_y))
        building_grid = load_texture("client/assets/building_places.png")
        grid_center_x = grid_margin + building_grid.width / 2
        grid_center_y = grid_bottom + building_grid.height / 2
        self._background.append(Sprite(building_grid, center_x=grid_center_x, center_y=grid_center_y))
        self._background.append(Sprite(building_grid, center_x=GAME_WIDTH - grid_center_x, center_y=grid_center_y))
        self._background.append(board)

    def _init_unit_shop(self) -> Sprite:
        buy_menu_sprite = Sprite(
            "client/assets/buy_menu.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )
        buy_menu_sprite.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen
        shop_left = buy_menu_sprite.center_x - buy_menu_sprite.width / 2
        self._shop_slots = {
            UnitType.FIGHTER: LBWH(shop_left + 5, 25, 18, 18),
            UnitType.TANK: LBWH(shop_left + 5, 5, 18, 18),
            UnitType.MAGE: LBWH(shop_left + 64, 25, 18, 18),
            UnitType.RANGER: LBWH(shop_left + 64, 5, 18, 18),
        }
        self._init_unit_prices()
        self._background.append(buy_menu_sprite)
        return buy_menu_sprite

    def _init_unit_prices(self) -> None:
        self._unit_shop_text = list[Text]()
        for unit_type, slot in self._shop_slots.items():
            unit_class = UNIT_TYPES.get(unit_type)
            if unit_class is None:
                continue
            text = Text(
                f"Cost: ${unit_class.COST}\nUpkeep: ${unit_class.UPKEEP}",
                x=slot.left + 20, # yes these are hardcoded, no i dont care
                y=slot.top - 1,
                font_size=6,
                font_name="Tiny5",
                anchor_x="left",
                anchor_y="top",
                multiline=True,
                width=40
            )
            text.label.set_style("margin_bottom", -1)
            self._unit_shop_text.append(text)

    def _init_building_shop(self, buy_menu_sprite: Sprite) -> None:
        buildings_panel = Sprite(
            "client/assets/buildings_panel.png",
            scale=1,
            center_x=0,
            center_y=GAME_HEIGHT / 2,
        )
        buildings_panel.center_x += buildings_panel.width / 2
        buildings_panel.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen
        self._building_shop_slots = {
            BuildingKind.BANK: LBWH(5, 25, 18, 18),
            BuildingKind.LUMBER_MILL: LBWH(5, 5, 18, 18),
            BuildingKind.MINE: LBWH(42, 25, 18, 18),
        }
        self._building_textures = {BuildingKind.BANK: load_texture("client/assets/bank.png")}
        self._building_price = Text("", 0, 0, font_size=6, font_name="Tiny5", anchor_y="center")
        self._background.append(buildings_panel)

    def _load_resource_icons(self) -> None:
        self._resource_icons = {
            Resource.GOLD: load_texture("client/assets/coin.png"),
            Resource.WOOD: load_texture("client/assets/wood.png"),
            Resource.IRON: load_texture("client/assets/iron.png"),
            Resource.GEMS: load_texture("client/assets/gem.png"),
        }

    def _init_upgrade_panel(self, buy_menu_sprite: Sprite) -> None:
        self._upgrade_panel = UpgradePanel(
            LBWH(buy_menu_sprite.center_x, 0, buy_menu_sprite.width / 2, buy_menu_sprite.height),
            self._resource_icons,
        )

    def _init_resource_panel(self, buy_menu_sprite: Sprite) -> None:
        resource_panel = Sprite(
            "client/assets/resource_panel.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )
        resource_panel.center_x += buy_menu_sprite.width / 2 + math.ceil(resource_panel.width / 2)
        resource_panel.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen
        resource_left = resource_panel.center_x - resource_panel.width / 2
        self._init_preparation_controls(resource_left + resource_panel.width)
        self._init_resource_balances(resource_left)
        self._init_status_label(resource_panel)
        self._background.append(resource_panel)

    def _init_preparation_controls(self, panel_right: float) -> None:
        self._ready_button = LBWH(panel_right - 39, 5, 34, 9)
        self._ready_label = Text(
            "Ready", self._ready_button.center_x, self._ready_button.center_y,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center",
        )
        self._undo_button = LBWH(self._ready_button.left, self._ready_button.top + 3, 34, 9)
        self._undo_label = Text(
            "Undo", self._undo_button.center_x, self._undo_button.center_y,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center",
        )
        self._sell_button = LBWH(self._undo_button.left, self._undo_button.top + 3, 34, 9)
        self._sell_label = Text(
            "Sell", self._sell_button.center_x, self._sell_button.center_y,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center",
        )

    def _init_resource_balances(self, resource_left: float) -> None:
        gold_color = (255, 220, 140)
        balance_left = resource_left + 5
        self._net_income_label = Text(
            "", balance_left, 31, color=gold_color, font_size=6, font_name="Tiny5", anchor_y="center",
        )
        # Each balance has an icon rectangle and an amount label.
        self._resource_balances: dict[Resource, tuple[Rect, Text]] = {}
        for resource, icon in {
            Resource.GOLD: LBWH(balance_left, 36, 6, 6),
            Resource.WOOD: LBWH(balance_left, 16, 6, 6),
            Resource.IRON: LBWH(balance_left, 6, 6, 6),
            Resource.GEMS: LBWH(42, 11, 6, 6),
        }.items():
            label = Text(
                "", icon.right + 2, icon.center_y, color=gold_color if resource is Resource.GOLD else color.WHITE,
                font_size=6, font_name="Tiny5", anchor_y="center",
            )
            self._resource_balances[resource] = (icon, label)

    def _init_status_label(self, resource_panel: Sprite) -> None:
        self._status = Text(
            "", resource_panel.center_x, resource_panel.center_y + resource_panel.height / 2 + 8,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="bottom",
            multiline=True, width=int(resource_panel.width) - 16, align="center",
        )

    def _refresh_sprites(self) -> None:
        self._unit_sprites.clear()
        self._unit_sprites.extend(UnitSprite(unit) for unit in self._game_state.player(0).units)

    def _record_action(self, action: PreparationAction) -> bool:
        reason = self._game_state.apply_player_action(0, action)
        if reason is not None:
            self._show_action_rejection(reason)
            return False
        self._status.text = ""
        self._player_actions.append(action)
        self._refresh_sprites()
        return True

    def _restore_action_prefix(self, count: int) -> None:
        del self._player_actions[count:]
        self._game_state = deepcopy(self._preparation_start)
        failure = self._game_state.replay_player_actions(0, self._player_actions)
        if failure is not None:
            del self._player_actions[failure[0]:]
        self._refresh_sprites()

    @staticmethod
    def _describe_action(action: PreparationAction) -> str:
        match action:
            case PlaceUnitAction(unit_type=unit_type):
                return f"placed {unit_type.name.lower()}"
            case SellUnitAction():
                return "sold fighter"
            case UpgradeUnitAction(upgrade=upgrade):
                return f"upgraded {upgrade.value.replace('_', ' ')}"
            case PlaceBuildingAction(kind=kind):
                return f"placed {kind.value.replace('_', ' ') if kind is not None else 'building'}"
            case SellBuildingAction():
                return "sold building"
            case UpgradeBuildingAction(kind=kind):
                return f"upgraded {kind.value.replace('_', ' ') if kind is not None else 'building'}"

    def _reset_action_selection(self, *, clear_status: bool = False) -> None:
        self._selected_slot = None
        self._selected_unit = None
        self._upgrade_panel.clear()
        self._selling = False
        if clear_status:
            self._status.text = ""

    def _show_action_rejection(self, reason: ActionRejection) -> None:
        self._reset_action_selection()
        self._status.text = reason.value

    def _select_unit(self, unit: Unit) -> None:
        self._selected_unit = unit
        self._upgrade_panel.show(f"{unit.unit_type.name.title()} Lv. {unit.level}", unit.available_upgrades())

    def _submit_ready(self) -> None:
        conn = self._game.conn
        if conn is None:
            self._game.attempt_reconnection()
            return
        try:
            conn.send(ReadyEvent(self._player_actions.copy(), self._round_number))
        except ConnectionClosed:
            self._game.default_network_event_handler(DisconnectEvent())
            return
        self._reset_action_selection(clear_status=True)
        self._ready_pending = True
        self._ready_label.text = "Sending"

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
            if not self._ready_pending and not self._game_state.player(0).ready:
                raise RuntimeError("Received a round result before submitting Ready")
            if self._playback is not None:
                raise RuntimeError(f"Received a second result for round {event.round_number}")
            self._playback = CombatPlayback(event)
            self._ready_label.text = "Combat"
        else:
            self._game.default_network_event_handler(event)

    def _handle_ready_result(self, event: ReadyResultEvent) -> None:
        if not self._ready_pending:
            raise RuntimeError("Received a Ready result without a pending submission")
        self._ready_pending = False
        index = event.invalid_action_index
        if index is None:
            self._game_state.player(0).ready = True
            self._ready_label.text = "Ready!"
            return
        if event.reason is None:
            raise RuntimeError(f"Server rejected action {index} without a reason")
        if not 0 <= index < len(self._player_actions):
            raise RuntimeError(f"Server rejected action {index}, which was not submitted")
        action = self._describe_action(self._player_actions[index])
        self._restore_action_prefix(index)
        self._ready_label.text = "Ready"
        self._status.text = f"{action}: {event.reason.value}"

    def _advance_playback(self, delta_time: float) -> None:
        if self._playback is None:
            return
        finished = self._playback.update(delta_time)
        mismatch_tick = self._playback.mismatch_tick
        if not finished:
            if mismatch_tick is not None:
                self._status.text = f"Desync at tick {mismatch_tick}"
            return

        result = self._playback.result
        if result.castle_health == 0 or result.enemy_castle_health == 0:
            self._game_state.player(0).castle_health = result.castle_health
            self._game_state.player(1).castle_health = result.enemy_castle_health
            self._show_match_result(result.outcome)
            return

        self._start_next_round(result)
        self._show_round_summary(result, mismatch_tick)

    def _start_next_round(self, result: RoundResultEvent) -> None:
        self._playback = None
        self._round_number += 1
        self._ready_pending = False
        self._restore_round_state(result)
        self._preparation_start = deepcopy(self._game_state)
        self._refresh_sprites()
        self._player_actions.clear()
        self._reset_action_selection()
        self._ready_label.text = "Ready"

    def _restore_round_state(self, result: RoundResultEvent) -> None:
        self._game_state = GameState()
        player = self._game_state.player(0)
        enemy = self._game_state.player(1)

        player.castle_health = result.castle_health
        enemy.castle_health = result.enemy_castle_health
        player.buildings = {slot: BUILDING_TYPES[kind]() for slot, kind in result.buildings[result.player_index].items()}
        enemy.buildings = {slot: BUILDING_TYPES[kind]() for slot, kind in result.buildings[1 - result.player_index].items()}
        
        for resource, amount in result.resources.items():
            player.resources[Resource[resource]] = amount
        self._restore_friendly_formation(player, result)

    def _restore_friendly_formation(self, player: PlayerState, result: RoundResultEvent) -> None:
        for entry in result.formations[result.player_index]:
            if entry.cell in result.dismissed_units:
                continue
            x, y = entry.cell
            if result.player_index == 1:
                x = BOARD_SIZE_X - 1 - x
            unit = UNIT_TYPES[entry.unit_type]((x, y), self._game_state)
            unit.apply_upgrades(entry.upgrades)
            self._game_state.add_unit(player, unit)

    def _show_round_summary(self, result: RoundResultEvent, mismatch_tick: int | None) -> None:
        self._status.text = f"Round {result.round_number}: {result.outcome.value.capitalize()}"
        if result.castle_damage:
            castle = "Enemy castle" if result.outcome is RoundOutcome.WIN else "Your castle"
            self._status.text += f"\n{castle}: -{result.castle_damage} HP"
        if result.dismissed_units:
            self._status.text += f"\nUpkeep: {len(result.dismissed_units)} dismissed"
        if mismatch_tick is not None:
            self._status.text += f"\nDesync at tick {mismatch_tick}"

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
        if self._match_finished or self._ready_pending or self._game_state.player(0).ready:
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
        self._handle_unit_tile_click(Board.pos_to_cell(*point))

    def _handle_control_click(self, point: tuple[float, float]) -> bool:
        if self._game.username is not None and self._ready_button.point_in_rect(point):
            self._submit_ready()
            return True
        if self._undo_button.point_in_rect(point):
            if self._player_actions:
                self._restore_action_prefix(len(self._player_actions) - 1)
                self._reset_action_selection(clear_status=True)
            return True
        if self._sell_button.point_in_rect(point):
            player = self._game_state.player(0)
            if player.units or player.buildings:
                selling = not self._selling
                self._reset_action_selection()
                self._selling = selling
            return True
        return False

    def _select_shop_slot(self, point: tuple[float, float]) -> bool:
        return self._select_building_shop_slot(point) or self._select_unit_shop_slot(point)

    def _select_building_shop_slot(self, point: tuple[float, float]) -> bool:
        for kind, slot in self._building_shop_slots.items():
            if slot.point_in_rect(point):
                building_type = BUILDING_TYPES.get(kind)
                if building_type is None:
                    self._show_action_rejection(ActionRejection.UNAVAILABLE)
                    return True
                if not self._game_state.player(0).can_afford(building_type.COST):
                    self._show_action_rejection(ActionRejection.NOT_ENOUGH_RESOURCES)
                    return True
                self._reset_action_selection()
                self._selected_slot = slot
                return True
        return False

    def _select_unit_shop_slot(self, point: tuple[float, float]) -> bool:
        for unit_type, slot in self._shop_slots.items():
            if slot.point_in_rect(point):
                unit_class = UNIT_TYPES.get(unit_type)
                if unit_class is None:
                    self._show_action_rejection(ActionRejection.UNAVAILABLE)
                    return True
                if not self._game_state.can_buy(self._game_state.player(0), unit_class):
                    self._show_action_rejection(ActionRejection.NOT_ENOUGH_GOLD)
                    return True
                self._reset_action_selection()
                self._selected_slot = slot
                return True
        return False

    def _friendly_building_slot_at(self, point: tuple[float, float]) -> int | None:
        # You'd think building slots would be implemented using the Board class, but i'm very very lazy
        for index, slot in enumerate(self._building_slots[0]):
            if slot.point_in_rect(point):
                return index
        return None

    def _sell_at(self, point: tuple[float, float]) -> None:
        index = self._friendly_building_slot_at(point)
        if index is not None:
            action = SellBuildingAction(index)
        else:
            action = SellUnitAction(Board.pos_to_cell(*point))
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
        if self._game_state.player(0).can_afford(upgrade.cost):
            if self._record_action(UpgradeUnitAction(selected_unit.get_board_position(), upgrade_id)):
                self._select_unit(selected_unit)
        return True

    def _try_place_building_at(self, point: tuple[float, float]) -> bool:
        for kind, shop_slot in self._building_shop_slots.items():
            if self._selected_slot == shop_slot:
                index = self._friendly_building_slot_at(point)
                if index is None or self._record_action(PlaceBuildingAction(index, kind)):
                    self._reset_action_selection()
                return True
        return False

    def _handle_unit_tile_click(self, cell: tuple[int, int]) -> None:
        cell_x, cell_y = cell
        if not (0 <= cell_x < BOARD_SIZE_X // 2 and 0 <= cell_y < BOARD_SIZE_Y):
            self._reset_action_selection()
            return
        if self._selected_slot is None:
            unit = self._game_state.board.unit_at(cell)
            if unit is None:
                self._reset_action_selection()
            else:
                self._select_unit(unit)
            return
        for unit_type, slot in self._shop_slots.items():
            if self._selected_slot == slot:
                if self._record_action(PlaceUnitAction(cell, unit_type)):
                    self._reset_action_selection()
                return

    def _draw_castle_health(self) -> None:
        friendly_health = self._game_state.player(0).castle_health
        enemy_health = self._game_state.player(1).castle_health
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
        self._draw_castle_health_bar(0, friendly_health, FRIENDLY_OUTLINE)
        self._draw_castle_health_bar(1, enemy_health, ENEMY_OUTLINE)

    def _draw_castle_health_bar(self, index: int, health: int, fill_color: tuple[int, int, int]) -> None:
        bar = self._castle_health_bars[index]
        fill_width = round((bar.width - 2) * clamp(health / CASTLE_MAX_HEALTH, 0.0, 1.0))
        draw_rect_filled(self._castle_health_backgrounds[index], (24, 24, 30))
        draw_rect_filled(bar, (45, 45, 50))
        if fill_width:
            draw_rect_filled(LBWH(bar.left + 1, bar.bottom + 1, fill_width, bar.height - 2), fill_color)
        draw_rect_outline(bar, color.LIGHT_GRAY)
        label = self._castle_health_labels[index]
        label.text = f"Castle {health} / {CASTLE_MAX_HEALTH}"
        label.draw()

    def _draw_buildings(self) -> None:
        for side, slots in enumerate(self._building_slots):
            if self._playback is None:
                buildings = self._game_state.player(side).building_kinds
            else:
                result = self._playback.result
                server_index = result.player_index if side == 0 else 1 - result.player_index
                buildings = result.buildings[server_index]
            for index, kind in buildings.items():
                texture = self._building_textures.get(kind)
                if texture is not None:
                    slot = slots[index]
                    rect = XYWH(slot.center_x, slot.center_y, _BUILDING_ICON_SIZE, _BUILDING_ICON_SIZE)
                    draw_texture_rect(texture, rect, pixelated=True)

    def _draw_building_shop(self, player: PlayerState) -> None:
        for kind, slot in self._building_shop_slots.items():
            building_type = BUILDING_TYPES.get(kind)
            if building_type is None or not player.can_afford(building_type.COST):
                draw_rect_filled(slot, _UNAFFORDABLE_SHOP_TINT)
            if building_type is None:
                continue
            price_bottom = slot.center_y - 3 + (len(building_type.COST) - 1) * 4
            for index, (resource, amount) in enumerate(building_type.COST.items()):
                icon = LBWH(slot.right + 2, price_bottom - index * 8, 6, 6)
                draw_texture_rect(self._resource_icons[resource], icon, pixelated=True)
                self._building_price.x = icon.right + 2
                self._building_price.y = icon.center_y
                self._building_price.text = f"${amount}"
                self._building_price.draw()

    def _draw_resource_balances(self, player: PlayerState) -> None:
        for resource, (icon, label) in self._resource_balances.items():
            amount = player.resources[resource]
            if resource is Resource.GEMS and amount == 0:
                continue
            draw_texture_rect(self._resource_icons[resource], icon, pixelated=True)
            label.text = f"${amount}" if resource is Resource.GOLD else str(amount)
            label.draw()
        net_income = player.resource_income(Resource.GOLD) - player.gold_upkeep
        self._net_income_label.text = f"{net_income:+d}/round"
        self._net_income_label.draw()

    def _draw_scene(self) -> None:
        self._background.draw(pixelated=True)
        player = self._game_state.player(0)
        self._dim_unavailable_units(player)
        self._draw_castle_health()
        self._draw_buildings()
        self._draw_building_shop(player)
        self._draw_resource_balances(player)
        self._draw_units()
        self._draw_selection()
        for text in self._unit_shop_text:
            text.draw()
        self._upgrade_panel.draw(player, _UNAFFORDABLE_SHOP_TINT)
        self._draw_preparation_controls(player)
        self._draw_status()
        if self._match_finished:
            draw_rect_filled(LBWH(0, 0, GAME_WIDTH, GAME_HEIGHT), (0, 0, 0, 185))

    def _dim_unavailable_units(self, player: PlayerState) -> None:
        for unit_type, slot in self._shop_slots.items():
            unit_class = UNIT_TYPES.get(unit_type)
            if unit_class is None or not self._game_state.can_buy(player, unit_class):
                draw_rect_filled(slot, _UNAFFORDABLE_SHOP_TINT)

    def _draw_units(self) -> None:
        if self._playback is None:
            self._unit_sprites.draw(pixelated=True)
        else:
            self._playback.draw(self._castle_health_bars[0].center, self._castle_health_bars[1].center)

    def _draw_selection(self) -> None:
        if self._selected_slot is not None:
            draw_rect_filled(self._enemy_field, (255, 0, 0, 80))
            draw_rect_filled(self._enemy_building_area, (255, 0, 0, 80))
            draw_rect_outline(self._selected_slot, color.WHITE)
        elif self._selling:
            draw_rect_filled(self._board_area, (255, 0, 0, 80))
            draw_rect_filled(self._player_building_area, (255, 0, 0, 80))
            draw_rect_filled(self._enemy_building_area, (255, 0, 0, 80))
        elif self._selected_unit is not None:
            x, y = Board.cell_to_pos(*self._selected_unit.get_board_position())
            draw_rect_outline(XYWH(x + 2, y + 2, BOARD_CELLS_SIZE_X - 4, BOARD_CELLS_SIZE_Y - 4), color.WHITE)

    def _draw_preparation_controls(self, player: PlayerState) -> None:
        editing = not self._ready_pending and not player.ready
        self._undo_label.color = color.WHITE if editing and self._player_actions else color.GRAY
        draw_rect_outline(self._undo_button, self._undo_label.color)
        self._undo_label.draw()
        self._sell_label.color = color.WHITE if editing and (player.units or player.buildings) else color.GRAY
        draw_rect_outline(self._sell_button, color.RED if self._selling else self._sell_label.color)
        self._sell_label.draw()
        if self._game.username is not None:
            draw_rect_outline(self._ready_button, color.WHITE)
            self._ready_label.draw()

    def _draw_status(self) -> None:
        if not self._status.text:
            return
        width = self._status.width
        assert width is not None
        background = LBWH(
            self._status.x - width / 2 - 4, self._status.y - 4,
            width + 8, self._status.content_height + 8,
        )
        draw_rect_filled(background, (24, 24, 30))
        self._status.draw()
