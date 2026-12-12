import math
from enum import Enum, auto

from arcade import LBWH, XYWH, Sprite, SpriteList, Text, Texture, color, draw_rect_filled, draw_rect_outline, load_texture, draw_texture_rect
from arcade.types import Rect

from client.constants import ENEMY_OUTLINE, FRIENDLY_OUTLINE, GAME_HEIGHT, GAME_WIDTH, CONTROLS_BUTTON_SIDE, GOLD_COLOR
from shared.game.constants import CASTLE_MAX_HEALTH
from shared.game.geometry import Position
from shared.game.player_state import PlayerState, Resource
from shared.utils import clamp


class PreparationControl(Enum):
    READY = auto()
    UNDO = auto()
    SELL = auto()
    KEYBINDS = auto()


class MatchHUD:
    def __init__(
        self, background: SpriteList[Sprite], buy_menu_sprite: Sprite,
        side_width: float, resource_icons: dict[Resource, Texture],
    ) -> None:
        self._resource_icons = resource_icons
        self._init_castle_health(side_width)
        self._init_controls_button()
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
        background.append(resource_panel)

    def _init_castle_health(self, board_start_x: float) -> None:
        # Castle UI is stored in local display order, friendly then enemy.
        castle_sides = (0, GAME_WIDTH - board_start_x)
        self._castle_health_backgrounds = [LBWH(x + 4, GAME_HEIGHT - 30, board_start_x - 8, 25) for x in castle_sides]
        self._castle_health_bars = [LBWH(x + 8, GAME_HEIGHT - 17, board_start_x - 16, 8) for x in castle_sides]
        self._castle_health_labels = [
            Text("", bar.center_x, bar.bottom - 7, font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="center")
            for bar in self._castle_health_bars
        ]

    def _init_controls_button(self) -> None:
        # Centered under the enemy castle's health, between the two columns of building slots.
        enemy_health = self._castle_health_backgrounds[1]
        self._controls_button_rect = LBWH(
            enemy_health.center_x - CONTROLS_BUTTON_SIDE / 2, enemy_health.bottom - CONTROLS_BUTTON_SIDE - 2,
            CONTROLS_BUTTON_SIDE, CONTROLS_BUTTON_SIDE,
        )
        self._controls_button_icon = load_texture("client/assets/controls.png")
        self.controls_button_center = Position(self._controls_button_rect.center_x, self._controls_button_rect.center_y)
        self.controls_button_size = Position(CONTROLS_BUTTON_SIDE, CONTROLS_BUTTON_SIDE)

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
        balance_left = resource_left + 5
        self._net_gold_income_label = Text(
            "", balance_left, 31, color=GOLD_COLOR, font_size=6, font_name="Tiny5", anchor_y="center",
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
                "", icon.right + 2, icon.center_y, color=GOLD_COLOR if resource is Resource.GOLD else color.WHITE,
                font_size=6, font_name="Tiny5", anchor_y="center",
            )
            self._resource_balances[resource] = (icon, label)

    def _init_status_label(self, resource_panel: Sprite) -> None:
        self._status = Text(
            "", resource_panel.center_x, resource_panel.center_y + resource_panel.height / 2 + 8,
            font_size=6, font_name="Tiny5", anchor_x="center", anchor_y="bottom",
            multiline=True, width=int(resource_panel.width) - 16, align="center",
        )

    def control_at(self, position: Position, *, online: bool) -> PreparationControl | None:
        if online and self._ready_button.point_in_rect(position):
            return PreparationControl.READY
        if self._undo_button.point_in_rect(position):
            return PreparationControl.UNDO
        if self._sell_button.point_in_rect(position):
            return PreparationControl.SELL
        if self._controls_button_rect.point_in_rect(position):
            return PreparationControl.KEYBINDS
        return None

    def set_ready_label(self, text: str) -> None:
        self._ready_label.text = text

    def set_status(self, text: str) -> None:
        self._status.text = text

    def castle_centers(self) -> tuple[Position, Position]:
        """Return the centers of the friendly and enemy castle bars, in that order."""
        friendly, enemy = self._castle_health_bars
        return Position(*friendly.center), Position(*enemy.center)

    def draw_castle_health(self, friendly_health: int, enemy_health: int) -> None:
        self._draw_castle_health_bar(0, friendly_health, FRIENDLY_OUTLINE)
        self._draw_castle_health_bar(1, enemy_health, ENEMY_OUTLINE)

    def draw_controls_button(self) -> None:
        draw_texture_rect(self._controls_button_icon, self._controls_button_rect, pixelated=True)

    def highlight_controls_button(self) -> None:
        rect = self._controls_button_rect
        draw_rect_outline(XYWH(rect.center_x, rect.center_y, CONTROLS_BUTTON_SIDE + 2, CONTROLS_BUTTON_SIDE + 2), color.WHITE)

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

    def draw_resource_balances(self, player: PlayerState) -> None:
        for resource, (icon, label) in self._resource_balances.items():
            amount = player.resources[resource]
            income = player.resource_income(resource)
            if resource is Resource.GEMS and amount == 0:
                continue
            draw_texture_rect(self._resource_icons[resource], icon, pixelated=True)
            label.text = f"${amount}" if resource is Resource.GOLD else f"{amount} + {income}/rnd"
            label.draw()
        net_income = player.resource_income(Resource.GOLD) - player.gold_upkeep
        self._net_gold_income_label.text = f"+${net_income}/rnd"
        self._net_gold_income_label.draw()

    def draw_controls(self, *, can_undo: bool, can_sell: bool, selling: bool, online: bool) -> None:
        self._undo_label.color = color.WHITE if can_undo else color.GRAY
        draw_rect_outline(self._undo_button, self._undo_label.color)
        self._undo_label.draw()
        self._sell_label.color = color.WHITE if can_sell else color.GRAY
        draw_rect_outline(self._sell_button, color.RED if selling else self._sell_label.color)
        self._sell_label.draw()
        if online:
            draw_rect_outline(self._ready_button, color.WHITE)
            self._ready_label.draw()

    def draw_status(self) -> None:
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
