from arcade import LBWH, Sprite, SpriteList, Text, Texture, color, draw_rect_filled, draw_rect_outline, draw_texture_rect
from arcade.types import Rect

from client.constants import GAME_HEIGHT, GAME_WIDTH
from shared.game.building import BUILDING_TYPES, BuildingKind
from shared.game.game_state import GameState
from shared.game.player_action import ActionRejection
from shared.game.player_state import PlayerState, Resource
from shared.game.units import UNIT_TYPES
from shared.game.units.unit import UnitType

UNAFFORDABLE_SHOP_TINT = (32, 32, 32, 150)
type ShopItem = UnitType | BuildingKind


class Shops:
    def __init__(self, background: SpriteList[Sprite], resource_icons: dict[Resource, Texture]) -> None:
        self._resource_icons = resource_icons
        self.buy_menu = self._init_unit_shop()
        self.upgrade_area = LBWH(self.buy_menu.center_x, 0, self.buy_menu.width / 2, self.buy_menu.height)
        background.append(self.buy_menu)
        background.append(self._init_building_shop())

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

    def _init_building_shop(self) -> Sprite:
        buildings_panel = Sprite(
            "client/assets/buildings_panel.png",
            scale=1,
            center_x=0,
            center_y=GAME_HEIGHT / 2,
        )
        buildings_panel.center_x += buildings_panel.width / 2
        buildings_panel.center_y -= (GAME_HEIGHT - self.buy_menu.height) / 2 # Align it to the bottom of the screen
        self._building_shop_slots = {
            BuildingKind.BANK: LBWH(5, 25, 18, 18),
            BuildingKind.LUMBER_MILL: LBWH(5, 5, 18, 18),
            BuildingKind.MINE: LBWH(42, 25, 18, 18),
        }
        self._building_price = Text("", 0, 0, font_size=6, font_name="Tiny5", anchor_y="center")
        return buildings_panel

    def item_at(self, point: tuple[float, float]) -> ShopItem | None:
        for kind, slot in self._building_shop_slots.items():
            if slot.point_in_rect(point):
                return kind
        for unit_type, slot in self._shop_slots.items():
            if slot.point_in_rect(point):
                return unit_type
        return None

    @staticmethod
    def rejection_for(item: ShopItem, state: GameState) -> ActionRejection | None:
        player = state.player(0)
        if isinstance(item, BuildingKind):
            building_type = BUILDING_TYPES.get(item)
            if building_type is None:
                return ActionRejection.UNAVAILABLE
            if not player.can_afford(building_type.COST):
                return ActionRejection.NOT_ENOUGH_RESOURCES
        else:
            unit_class = UNIT_TYPES.get(item)
            if unit_class is None:
                return ActionRejection.UNAVAILABLE
            if not state.can_buy(player, unit_class):
                return ActionRejection.NOT_ENOUGH_GOLD
        return None

    def dim_unavailable_units(self, state: GameState) -> None:
        for unit_type, slot in self._shop_slots.items():
            if self.rejection_for(unit_type, state) is not None:
                draw_rect_filled(slot, UNAFFORDABLE_SHOP_TINT)

    def highlight(self, item: ShopItem) -> None:
        slot = self._building_shop_slots[item] if isinstance(item, BuildingKind) else self._shop_slots[item]
        draw_rect_outline(slot, color.WHITE)

    def draw_unit_prices(self) -> None:
        for text in self._unit_shop_text:
            text.draw()

    def draw_building_shop(self, player: PlayerState) -> None:
        for kind, slot in self._building_shop_slots.items():
            building_type = BUILDING_TYPES.get(kind)
            if building_type is None or not player.can_afford(building_type.COST):
                draw_rect_filled(slot, UNAFFORDABLE_SHOP_TINT)
            if building_type is not None:
                self._draw_building_prices(slot, building_type.COST)

    def _draw_building_prices(self, slot: Rect, cost: dict[Resource, int]) -> None:
        price_bottom = slot.center_y - 3 + (len(cost) - 1) * 4
        for index, (resource, amount) in enumerate(cost.items()):
            icon = LBWH(slot.right + 2, price_bottom - index * 8, 6, 6)
            draw_texture_rect(self._resource_icons[resource], icon, pixelated=True)
            self._building_price.x = icon.right + 2
            self._building_price.y = icon.center_y
            self._building_price.text = f"${amount}"
            self._building_price.draw()
