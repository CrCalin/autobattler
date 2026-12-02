from dataclasses import dataclass

from arcade import LBWH, Text, Texture, color, draw_rect_filled, draw_rect_outline, draw_texture_rect
from arcade.types import Rect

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
        self.rect = rect
        self.resource_icons = resource_icons
        self.title = Text("", rect.left + 5, rect.top - 7, font_name="Tiny5", font_size=6, anchor_y="center")
        self.cost_amount = Text("", 0, 0, font_name="Tiny5", font_size=6, anchor_y="center")
        self.options: dict[UpgradeId, UpgradeOption] = {}

    def clear(self) -> None:
        self.title.text = ""
        self.options.clear()

    def show(self, title: str, upgrades: dict[UpgradeId, Upgrade]) -> None:
        self.clear()
        self.title.text = title
        for index, (key, upgrade) in enumerate(upgrades.items()):
            left = self.rect.left + 5 + index * 60
            bottom = self.rect.bottom + 5
            rect = LBWH(left, bottom, 57, 28)
            name = Text(upgrade.name, left + 4, bottom + 21, font_name="Tiny5", font_size=6, anchor_y="center")
            effects = Text(upgrade.effects, left + 4, bottom + 13, font_name="Tiny5", font_size=6, anchor_y="center")
            self.options[key] = UpgradeOption(upgrade, rect, name, effects)

    def upgrade_at(self, point: tuple[float, float]) -> UpgradeId | None:
        for key, option in self.options.items():
            if option.rect.point_in_rect(point):
                return key
        return None

    def draw(self, player: PlayerState, disabled_tint: tuple[int, int, int, int]) -> None:
        if self.title.text:
            self.title.draw()
        for option in self.options.values():
            draw_rect_outline(option.rect, color.WHITE)
            option.name.draw()
            option.effects.draw()
            cost_left = option.rect.left + 4
            for resource, amount in option.upgrade.cost.items():
                icon = LBWH(cost_left, option.rect.bottom + 2, 6, 6)
                draw_texture_rect(self.resource_icons[resource], icon, pixelated=True)
                self.cost_amount.x = icon.right + 1
                self.cost_amount.y = icon.center_y
                self.cost_amount.text = str(amount)
                self.cost_amount.draw()
                cost_left = self.cost_amount.x + self.cost_amount.content_width + 3
            if not player.can_afford(option.upgrade.cost):
                draw_rect_filled(option.rect, disabled_tint)
