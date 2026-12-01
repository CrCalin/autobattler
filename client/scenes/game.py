import math
from copy import deepcopy

from arcade import (
    LBWH, MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, Sprite, SpriteList, Text, color,
    draw_rect_filled, draw_rect_outline,
)
from arcade.gui import UIAnchorLayout, UIBoxLayout, UIFlatButton, UILabel
from arcade.types import Rect
from websockets import ConnectionClosed

from client.constants import GAME_HEIGHT, GAME_WIDTH
from client import scenes
from client.scenes.combat_playback import CombatPlayback, ENEMY_OUTLINE, FRIENDLY_OUTLINE
from client.scenes.game_objects.board import BOARD_HEIGHT, BOARD_WIDTH, Board
from client.scenes.game_objects.units.unit_sprite import UnitSprite
from client.ui_helpers import tree_from_dict
from shared.game.constants import BOARD_SIZE_X, CASTLE_MAX_HEALTH
from shared.game.game_state import GameState
from shared.game.player_action import (
    ActionRejection, PlaceBuildingAction, PlaceUnitAction, PreparationAction, SellUnitAction,
    UpgradeBuildingAction, UpgradeUnitAction,
)
from shared.game.player_state import BASE_RESOURCE_INCOME, Resource
from shared.game.units.unit import Unit
from shared.network import DisconnectEvent, ReadyEvent, ReadyResultEvent, RoundOutcome, RoundResultEvent
from shared.utils import clamp


class GameScene(scenes.Scene):
    def _init_game(self):
        board = Board()

        buy_menu_sprite = Sprite(
            "client/assets/buy_menu.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )
        buy_menu_sprite.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen
        shop_left = buy_menu_sprite.center_x - buy_menu_sprite.width / 2
        self.shop_slots = [
            LBWH(shop_left + x, y, 18, 18)
            for x in (5, 64)
            for y in (5, 25)
        ]
        self.selected_slot: Rect | None = None
        self.selling = False
        self.preparation_start = GameState()
        self.game_state = deepcopy(self.preparation_start)
        self.player_actions: list[PreparationAction] = []
        self.round_number = 1
        self.playback: CombatPlayback | None = None
        self.unit_sprites = SpriteList[UnitSprite]()
        self.ready_pending = False
        self.match_finished = False

        buildings_panel = Sprite(
            "client/assets/buildings_panel.png",
            scale=1,
            center_x=0,
            center_y=GAME_HEIGHT / 2,
        )
        buildings_panel.center_x += buildings_panel.width / 2
        buildings_panel.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen
        resource_panel = Sprite(
            "client/assets/resource_panel.png",
            scale=1,
            center_x=GAME_WIDTH / 2,
            center_y=GAME_HEIGHT / 2,
        )
        resource_panel.center_x += buy_menu_sprite.width / 2 + math.ceil(resource_panel.width / 2)
        resource_panel.center_y -= (GAME_HEIGHT - buy_menu_sprite.height) / 2 # Align it to the bottom of the screen
        resource_left = resource_panel.center_x - resource_panel.width / 2
        self.ready_button = LBWH(resource_left + resource_panel.width - 39, 5, 34, 9)
        self.ready_label = Text(
            "Ready", self.ready_button.center_x, self.ready_button.center_y,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center",
        )
        self.undo_button = LBWH(self.ready_button.left, self.ready_button.top + 3, 34, 9)
        self.undo_label = Text(
            "Undo", self.undo_button.center_x, self.undo_button.center_y,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center",
        )
        self.sell_button = LBWH(self.undo_button.left, self.undo_button.top + 3, 34, 9)
        self.sell_label = Text(
            "Sell", self.sell_button.center_x, self.sell_button.center_y,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center",
        )
        self.gold_label = Text(
            "", resource_left + 5, resource_panel.center_y + resource_panel.height / 2 - 7,
            color=(255, 220, 140), font_size=6, font_name="Tiny5", anchor_x="left", anchor_y="top",
            multiline=True, width=int(self.ready_button.left - resource_left) - 9,
        )
        self.status = Text(
            "", resource_panel.center_x, resource_panel.center_y + resource_panel.height / 2 + 8,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="bottom",
            multiline=True, width=int(resource_panel.width) - 16, align="center",
        )

        board_start_x = GAME_WIDTH / 2 - BOARD_WIDTH / 2
        board_end_y = GAME_HEIGHT - BOARD_HEIGHT
        # Castle UI is stored in local display order, friendly then enemy.
        castle_sides = (0, GAME_WIDTH - board_start_x)
        self.castle_health_backgrounds = [LBWH(x + 4, GAME_HEIGHT - 30, board_start_x - 8, 25) for x in castle_sides]
        self.castle_health_bars = [LBWH(x + 8, GAME_HEIGHT - 17, board_start_x - 16, 8) for x in castle_sides]
        self.castle_health_labels = [
            Text("", bar.center_x, bar.bottom - 7, font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center")
            for bar in self.castle_health_bars
        ]
        self.player_field = LBWH(board_start_x, board_end_y, BOARD_WIDTH / 2, BOARD_HEIGHT)
        self.enemy_field = LBWH(board.center_x, board_end_y, BOARD_WIDTH / 2, BOARD_HEIGHT)
        self.unit_shop_text = list[Text]()
        unit_price_text = f"Cost: ${Unit.COST}\nUpkeep: ${Unit.UPKEEP}"
        self.unit_shop_text.append(Text(
            unit_price_text,
            x=board_start_x + 25, # yes these are hardcoded, no i dont care
            y=board_end_y - 6,
            font_size=6,
            font_name="Tiny5",
            anchor_x="left",
            anchor_y="top",
            multiline=True,
            width=40
        ))
        self.unit_shop_text.append(Text(
            unit_price_text,
            x=board_start_x + 25, # yes these are hardcoded, no i dont care
            y=board_end_y - 26,
            font_size=6,
            font_name="Tiny5",
            anchor_x="left",
            anchor_y="top",
            multiline=True,
            width=40
        ))
        self.unit_shop_text.append(Text(
            unit_price_text,
            x=board_start_x + 85, # yes these are hardcoded, no i dont care
            y=board_end_y - 6,
            font_size=6,
            font_name="Tiny5",
            anchor_x="left",
            anchor_y="top",
            multiline=True,
            width=40
        ))
        self.unit_shop_text.append(Text(
            unit_price_text,
            x=board_start_x + 85, # yes these are hardcoded, no i dont care
            y=board_end_y - 26,
            font_size=6,
            font_name="Tiny5",
            anchor_x="left",
            anchor_y="top",
            multiline=True,
            width=40
        ))

        for text in self.unit_shop_text:
            text.label.set_style("margin_bottom", -1)

        self.background = SpriteList()
        side_center_x = board_start_x / 2
        self.background.append(Sprite("client/background1.png", center_x=side_center_x, center_y=board.center_y))
        self.background.append(Sprite("client/background2.png", center_x=GAME_WIDTH - side_center_x, center_y=board.center_y))
        self.background.append(board)
        self.background.append(buy_menu_sprite)
        self.background.append(buildings_panel)
        self.background.append(resource_panel)

    def _refresh_sprites(self):
        self.unit_sprites.clear()
        self.unit_sprites.extend(UnitSprite(unit) for unit in self.game_state.player(0).units)

    def _record_action(self, action: PreparationAction) -> bool:
        reason = self.game_state.apply_player_action(0, action)
        if reason is not None:
            self._show_action_rejection(reason)
            return False
        self.status.text = ""
        self.player_actions.append(action)
        self._refresh_sprites()
        return True

    def _restore_action_prefix(self, count: int):
        del self.player_actions[count:]
        self.game_state = deepcopy(self.preparation_start)
        failure = self.game_state.replay_player_actions(0, self.player_actions)
        if failure is not None:
            del self.player_actions[failure[0]:]
        self._refresh_sprites()

    @staticmethod
    def _describe_action(action: PreparationAction) -> str:
        match action:
            case PlaceUnitAction():
                return "placed fighter"
            case SellUnitAction():
                return "sold fighter"
            case UpgradeUnitAction():
                return "upgraded fighter"
            case PlaceBuildingAction(kind=kind):
                return f"placed {kind.replace('_', ' ')}"
            case UpgradeBuildingAction(kind=kind):
                return f"upgraded {(kind or 'building').replace('_', ' ')}"

    def _reset_action_selection(self, *, clear_status: bool = False):
        self.selected_slot = None
        self.selling = False
        if clear_status:
            self.status.text = ""

    def _show_action_rejection(self, reason: ActionRejection):
        self._reset_action_selection()
        self.status.text = reason.value

    def _submit_ready(self):
        conn = self.game.conn
        if conn is None:
            self.game.attempt_reconnection()
            return
        try:
            conn.send(ReadyEvent(self.player_actions.copy(), self.round_number))
        except ConnectionClosed:
            self.game.default_network_event_handler(DisconnectEvent())
            return
        self._reset_action_selection(clear_status=True)
        self.ready_pending = True
        self.ready_label.text = "Sending"

    def on_update(self, delta_time: float):
        if self.match_finished or self.game.username is None:
            return
        conn = self.game.conn
        if conn is None:
            self.game.attempt_reconnection()
            return
        for event in conn.poll():
            if isinstance(event, (ReadyResultEvent, RoundResultEvent)) and event.round_number != self.round_number:
                raise RuntimeError(f"Received result for round {event.round_number}, expected {self.round_number}")
            if isinstance(event, ReadyResultEvent):
                if not self.ready_pending:
                    raise RuntimeError("Received a Ready result without a pending submission")
                self.ready_pending = False
                if event.invalid_action_index is None:
                    self.game_state.player(0).ready = True
                    self.ready_label.text = "Ready!"
                else:
                    index = event.invalid_action_index
                    if event.reason is None:
                        raise RuntimeError(f"Server rejected action {index} without a reason")
                    if not 0 <= index < len(self.player_actions):
                        raise RuntimeError(f"Server rejected action {index}, which was not submitted")
                    action = self._describe_action(self.player_actions[index])
                    self._restore_action_prefix(index)
                    self.ready_label.text = "Ready"
                    self.status.text = f"{action}: {event.reason.value}"
            elif isinstance(event, RoundResultEvent):
                if not self.ready_pending and not self.game_state.player(0).ready:
                    raise RuntimeError("Received a round result before submitting Ready")
                if self.playback is not None:
                    raise RuntimeError(f"Received a second result for round {event.round_number}")
                self.playback = CombatPlayback(event)
                self.ready_label.text = "Combat"
            else:
                self.game.default_network_event_handler(event)

        if self.playback is None:
            return
        finished = self.playback.update(delta_time)
        mismatch_tick = self.playback.mismatch_tick
        if not finished:
            if mismatch_tick is not None:
                self.status.text = f"Desync at tick {mismatch_tick}"
            return

        result = self.playback.result
        if result.castle_health == 0 or result.enemy_castle_health == 0:
            self.game_state.player(0).castle_health = result.castle_health
            self.game_state.player(1).castle_health = result.enemy_castle_health
            self._show_match_result(result.outcome)
            return

        self.playback = None
        self.round_number += 1
        self.ready_pending = False
        self.game_state = GameState()
        player = self.game_state.player(0)

        player.castle_health = result.castle_health
        self.game_state.player(1).castle_health = result.enemy_castle_health
        
        for resource, amount in result.resources.items():
            player.resources[Resource[resource]] = amount
        for x, y in result.formations[result.player_index]:
            if (x, y) in result.dismissed_units:
                continue
            if result.player_index == 1:
                x = BOARD_SIZE_X - 1 - x
            self.game_state.add_unit(player, Unit((x, y), self.game_state))
        self.preparation_start = deepcopy(self.game_state)
        self._refresh_sprites()
        self.player_actions.clear()
        self._reset_action_selection()
        self.ready_label.text = "Ready"
        self.status.text = f"Round {result.round_number}: {result.outcome.value.capitalize()}"
        if result.castle_damage:
            castle = "Enemy castle" if result.outcome is RoundOutcome.WIN else "Your castle"
            self.status.text += f"\n{castle}: -{result.castle_damage} HP"
        if result.dismissed_units:
            self.status.text += f"\nUpkeep: {len(result.dismissed_units)} dismissed"
        if mismatch_tick is not None:
            self.status.text += f"\nDesync at tick {mismatch_tick}"

    def _show_match_result(self, outcome: RoundOutcome):
        self.match_finished = True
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

    def _on_main_menu_click(self, _):
        self.game.set_scene(scenes.MainMenuScene())

    def on_mouse_press(self, x: int, y: int, button: int, modifiers: int):
        if self.match_finished or self.ready_pending or self.game_state.player(0).ready:
            return
        if button == MOUSE_BUTTON_RIGHT:
            self._reset_action_selection()
            return
        if button != MOUSE_BUTTON_LEFT:
            return

        world_x, world_y, _ = self.camera.unproject((x, y))
        if self.game.username is not None and self.ready_button.point_in_rect((world_x, world_y)):
            self._submit_ready()
            return
        if self.undo_button.point_in_rect((world_x, world_y)):
            if self.player_actions:
                self._restore_action_prefix(len(self.player_actions) - 1)
                self._reset_action_selection(clear_status=True)
            return
        if self.sell_button.point_in_rect((world_x, world_y)):
            if self.game_state.player(0).units:
                self.selling = not self.selling
                self.selected_slot = None
            return
        for slot in self.shop_slots:
            if slot.point_in_rect((world_x, world_y)):
                if not self.game_state.can_buy(self.game_state.player(0), Unit):
                    self._show_action_rejection(ActionRejection.NOT_ENOUGH_GOLD)
                    return
                self.selected_slot = slot
                self.selling = False
                return

        if self.selling:
            if self._record_action(SellUnitAction(Board.pos_to_cell(world_x, world_y))):
                self._reset_action_selection()
            return
        if self.selected_slot is None:
            return
        if self._record_action(PlaceUnitAction(Board.pos_to_cell(world_x, world_y))):
            self._reset_action_selection()

    def _draw_castle_health(self):
        friendly_health = self.game_state.player(0).castle_health
        enemy_health = self.game_state.player(1).castle_health
        if self.playback is not None and self.playback.castle_hit_started is not None:
            result = self.playback.result
            damage = self.playback.castle_damage_shown()
            if damage == result.castle_damage:
                friendly_health = result.castle_health
                enemy_health = result.enemy_castle_health
            elif result.outcome is RoundOutcome.WIN: # These are just in case of a desync
                enemy_health = max(result.enemy_castle_health, enemy_health - damage)
            else:
                friendly_health = max(result.castle_health, friendly_health - damage)
        self._draw_castle_health_bar(0, friendly_health, FRIENDLY_OUTLINE)
        self._draw_castle_health_bar(1, enemy_health, ENEMY_OUTLINE)

    def _draw_castle_health_bar(self, index: int, health: int, fill_color: tuple[int, int, int]):
        bar = self.castle_health_bars[index]
        fill_width = round((bar.width - 2) * clamp(health / CASTLE_MAX_HEALTH, 0.0, 1.0))
        draw_rect_filled(self.castle_health_backgrounds[index], (24, 24, 30))
        draw_rect_filled(bar, (45, 45, 50))
        if fill_width:
            draw_rect_filled(LBWH(bar.left + 1, bar.bottom + 1, fill_width, bar.height - 2), fill_color)
        draw_rect_outline(bar, color.LIGHT_GRAY)
        label = self.castle_health_labels[index]
        label.text = f"Castle {health} / {CASTLE_MAX_HEALTH}"
        label.draw()

    def draw_scene(self):
        self.background.draw(pixelated=True)
        if not self.game_state.can_buy(self.game_state.player(0), Unit):
            for slot in self.shop_slots:
                draw_rect_filled(slot, (32, 32, 32, 150))
        self._draw_castle_health()
        player = self.game_state.player(0)
        gold = player.resources[Resource.GOLD]
        net_income = BASE_RESOURCE_INCOME[Resource.GOLD] - player.gold_upkeep
        sign = "+" if net_income >= 0 else "-"
        self.gold_label.text = f"Gold ${gold}\n{sign}${abs(net_income)}/round"
        self.gold_label.draw()
        if self.playback is None:
            self.unit_sprites.draw(pixelated=True)
        else:
            self.playback.draw(self.castle_health_bars[0].center, self.castle_health_bars[1].center)
        if self.selected_slot is not None:
            draw_rect_filled(self.enemy_field, (255, 0, 0, 80))
            draw_rect_outline(self.selected_slot, color.WHITE)
        elif self.selling:
            draw_rect_filled(self.player_field, (255, 0, 0, 80))
        for text in self.unit_shop_text:
            text.draw()
        editing = not self.ready_pending and not self.game_state.player(0).ready
        self.undo_label.color = color.WHITE if editing and self.player_actions else color.GRAY
        draw_rect_outline(self.undo_button, self.undo_label.color)
        self.undo_label.draw()
        self.sell_label.color = color.WHITE if editing and self.game_state.player(0).units else color.GRAY
        draw_rect_outline(self.sell_button, color.RED if self.selling else self.sell_label.color)
        self.sell_label.draw()
        if self.game.username is not None:
            draw_rect_outline(self.ready_button, color.WHITE)
            self.ready_label.draw()
        if self.status.text:
            width = self.status.width
            assert width is not None
            background = LBWH(
                self.status.x - width / 2 - 4, self.status.y - 4,
                width + 8, self.status.content_height + 8,
            )
            draw_rect_filled(background, (24, 24, 30))
            self.status.draw()
        if self.match_finished:
            draw_rect_filled(LBWH(0, 0, GAME_WIDTH, GAME_HEIGHT), (0, 0, 0, 185))
