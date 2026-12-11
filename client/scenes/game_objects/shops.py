from collections.abc import Iterator

from arcade import LBWH, Sprite, SpriteList, Text, Texture, color, draw_rect_filled, draw_rect_outline, draw_texture_rect
from arcade.types import Rect

from client.constants import GAME_WIDTH, GOLD_COLOR
from shared.game.building import BUILDING_TYPES, BuildingKind
from shared.game.game_state import GameState
from shared.game.geometry import Position
from shared.game.player_action import ActionRejection
from shared.game.player_state import Resource
from shared.game.units import UNIT_TYPES
from shared.game.units.unit import UnitType

UNAFFORDABLE_SHOP_TINT = (32, 32, 32, 150)
_SLOT_SIZE = 18

type ShopItem = UnitType | BuildingKind
# One line of a price: the resource iconand the text next to it
type PriceLine = tuple[Resource, str]


class Shops:
    """The unit shop (bottom middle) and the building shop (bottom left)."""

    def __init__(self, background: SpriteList[Sprite], resource_icons: dict[Resource, Texture]) -> None:
        self._resource_icons = resource_icons
        # One text reused for every price
        self._price_text = Text("", 0, 0, font_size=6, font_name="Tiny5", anchor_y="center")

        self.buy_menu = self._init_unit_shop()
        building_panel = self._init_building_shop()
        background.append(self.buy_menu)
        background.append(building_panel)

        # Where the upgrades are shown
        self.upgrade_area = LBWH(self.buy_menu.center_x, 0, self.buy_menu.width / 2, self.buy_menu.height)

    def _init_unit_shop(self) -> Sprite:
        panel = self._bottom_panel("client/assets/buy_menu.png")
        panel.center_x = GAME_WIDTH / 2
        left = panel.left
        self._unit_slots: dict[UnitType, Rect] = {
            UnitType.FIGHTER: LBWH(left + 5, 25, _SLOT_SIZE, _SLOT_SIZE),
            UnitType.TANK: LBWH(left + 5, 5, _SLOT_SIZE, _SLOT_SIZE),
            UnitType.MAGE: LBWH(left + 64, 25, _SLOT_SIZE, _SLOT_SIZE),
            UnitType.RANGER: LBWH(left + 64, 5, _SLOT_SIZE, _SLOT_SIZE),
        }
        return panel

    def _init_building_shop(self) -> Sprite:
        panel = self._bottom_panel("client/assets/buildings_panel.png")
        panel.left = 0
        left = panel.left
        self._building_slots: dict[BuildingKind, Rect] = {
            BuildingKind.BANK: LBWH(left + 5, 25, _SLOT_SIZE, _SLOT_SIZE),
            BuildingKind.MILL: LBWH(left + 5, 5, _SLOT_SIZE, _SLOT_SIZE),
            BuildingKind.MINE: LBWH(left + 42, 25, _SLOT_SIZE, _SLOT_SIZE),
        }
        return panel

    @staticmethod
    def _bottom_panel(texture_path: str) -> Sprite:
        panel = Sprite(texture_path, scale=1)
        panel.bottom = 0  # aligned to the bottom of the screen
        return panel

    def _slots(self) -> Iterator[tuple[ShopItem, Rect]]:
        """Every shop slot, buildings first, then units."""
        yield from self._building_slots.items()
        yield from self._unit_slots.items()

    def _slot_of(self, item: ShopItem) -> Rect:
        if isinstance(item, BuildingKind):
            return self._building_slots[item]
        return self._unit_slots[item]

    def item_at(self, position: Position) -> ShopItem | None:
        for item, slot in self._slots():
            if slot.point_in_rect(position):
                return item
        return None

    @staticmethod
    def rejection_for(item: ShopItem, state: GameState) -> ActionRejection | None:
        """Why the player can't buy this item right now, or None if they can."""
        player = state.player(0)
        if isinstance(item, BuildingKind):
            building_class = BUILDING_TYPES.get(item)
            if building_class is None:
                return ActionRejection.UNAVAILABLE
            if not player.can_afford(building_class.COST):
                return ActionRejection.NOT_ENOUGH_RESOURCES
        else:
            unit_class = UNIT_TYPES.get(item)
            if unit_class is None:
                return ActionRejection.UNAVAILABLE
            if not state.can_buy(player, unit_class):
                return ActionRejection.NOT_ENOUGH_GOLD
        return None

    @staticmethod
    def _price_lines(item: ShopItem) -> list[PriceLine]:
        """What to show next to the slot. Empty for items that aren't in the game yet."""
        if isinstance(item, BuildingKind):
            building_class = BUILDING_TYPES.get(item)
            if building_class is None:
                return []
            return [(resource, f"{amount}") for resource, amount in building_class.COST.items()]

        unit_class = UNIT_TYPES.get(item)
        if unit_class is None:
            return []
        return [
            (Resource.GOLD, f"${unit_class.COST}"),
            (Resource.GOLD, f"${unit_class.UPKEEP}/rnd"),
        ]

    def draw(self, state: GameState) -> None:
        """Draw every slot's price, and dim the ones the player can't buy."""
        for item, slot in self._slots():
            if self.rejection_for(item, state) is not None:
                draw_rect_filled(slot, UNAFFORDABLE_SHOP_TINT)
            self._draw_prices(slot, self._price_lines(item))

    def highlight(self, item: ShopItem) -> None:
        draw_rect_outline(self._slot_of(item), color.WHITE)

    def _draw_prices(self, slot: Rect, lines: list[PriceLine]) -> None:
        """Draw one "icon amount" line per entry to the right of the slot, centred on it vertically."""
        price_bottom = slot.center_y - 3 + (len(lines) - 1) * 4
        for index, (resource, text) in enumerate(lines):
            icon = LBWH(slot.right + 2, price_bottom - index * 8, 6, 6)
            draw_texture_rect(self._resource_icons[resource], icon, pixelated=True)
            self._price_text.color = GOLD_COLOR if resource is Resource.GOLD else color.WHITE
            self._price_text.x = icon.right + 2
            self._price_text.y = icon.center_y
            self._price_text.text = text
            self._price_text.draw()
