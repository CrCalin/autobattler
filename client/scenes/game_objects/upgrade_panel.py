from dataclasses import dataclass

from arcade import LBWH, Text, Texture, color, draw_rect_filled, draw_rect_outline, draw_texture_rect
from arcade.types import Rect

from shared.game.geometry import Position
from shared.game.player_state import PlayerState, Resource
from shared.game.upgrade import Upgrade, UpgradeId


@dataclass
class UpgradeOption:
    upgrade: Upgrade
    rect: Rect
    name: Text
    effects: Text


class UpgradePanel:
    def __init__(self, rect: Rect, resource_icons: dict[Resource, Texture]) -> None:
        self._rect = rect
        self._resource_icons = resource_icons
        self._title = Text("", rect.left + 5, rect.top - 7, font_name="Tiny5", font_size=6, anchor_y="center")
        self._description = Text("", rect.left + 5, rect.top - 14, font_name="Tiny5", font_size=6, anchor_y="top", multiline=True, width=int(rect.width - 10))
        self._cost_amount = Text("", 0, 0, font_name="Tiny5", font_size=6, anchor_y="center")
        self._options: dict[UpgradeId, UpgradeOption] = {}

    def clear(self) -> None:
        self._title.text = ""
        self._description.text = ""
        self._options.clear()

    def show(self, title: str, upgrades: dict[UpgradeId, Upgrade]) -> None:
        self.clear()
        self._title.text = title
        for index, (key, upgrade) in enumerate(upgrades.items()):
            left = self._rect.left + 5 + index * 60
            bottom = self._rect.bottom + 5
            rect = LBWH(left, bottom, 57, 28)
            name = Text(upgrade.name, left + 4, bottom + 21, font_name="Tiny5", font_size=6, anchor_y="center")
            effects = Text(upgrade.effects, left + 4, bottom + 13, font_name="Tiny5", font_size=6, anchor_y="center")
            self._options[key] = UpgradeOption(upgrade, rect, name, effects)
        
    def show_description(self, title: str, description: str) -> None:
        self.clear()
        self._title.text = title
        self._description.text = description

    def upgrade_at(self, position: Position) -> UpgradeId | None:
        for key, option in self._options.items():
            if option.rect.point_in_rect(position):
                return key
        return None

    def draw(self, player: PlayerState, disabled_tint: tuple[int, int, int, int]) -> None:
        if self._title.text:
            self._title.draw()
        if self._description.text:
            self._description.draw()
        for option in self._options.values():
            draw_rect_outline(option.rect, color.WHITE)
            option.name.draw()
            option.effects.draw()
            cost_left = option.rect.left + 4
            for resource, amount in option.upgrade.cost.items():
                icon = LBWH(cost_left, option.rect.bottom + 2, 6, 6)
                draw_texture_rect(self._resource_icons[resource], icon, pixelated=True)
                self._cost_amount.x = icon.right + 1
                self._cost_amount.y = icon.center_y
                self._cost_amount.text = str(amount)
                self._cost_amount.draw()
                cost_left = self._cost_amount.x + self._cost_amount.content_width + 3
            if not player.can_afford(option.upgrade.cost):
                draw_rect_filled(option.rect, disabled_tint)
