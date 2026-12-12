from enum import Enum
from typing import ClassVar

from .player_state import Resource
from .upgrade import Upgradable, Upgrade, UpgradeId


class BuildingKind(Enum):
    BANK = "bank"
    MILL = "mill"
    MINE = "mine"


# ClassVar means static class variable
class Building(Upgradable):
    KIND: ClassVar[BuildingKind]
    COST: ClassVar[dict[Resource, int]]
    BASE_RESOURCE_INCOME: ClassVar[dict[Resource, int]] = {}
    DESCRIPTION: ClassVar[str] = ""

    def __init__(self) -> None:
        super().__init__()
        self.income: dict[Resource, int] = dict(self.BASE_RESOURCE_INCOME)
        self.upkeep_discount = 0

    def _add_income(self, resource: Resource, amount: int) -> None:
        self.income[resource] = self.income.get(resource, 0) + amount

    def stat_lines(self) -> list[str]:
        ret_list: list[str] = []
        for resource, num_generated in self.income.items():
            ret_list.append(f"{num_generated} {resource.name}/round")
        return ret_list


_BANK_INCOME_BONUS_1 = 6
_BANK_INCOME_BONUS_2 = 8
_BANK_INCOME_BONUS_3 = 12

class Bank(Building):
    KIND = BuildingKind.BANK
    COST = {Resource.WOOD: 3}
    BASE_RESOURCE_INCOME = {Resource.GOLD: 7}
    UPGRADES = {
        UpgradeId.BANK_INCOME_1: Upgrade("Vault", f"+{_BANK_INCOME_BONUS_1} gold/rnd", {Resource.WOOD: 3}),
        UpgradeId.BANK_INCOME_2: Upgrade("Treasury", f"+{_BANK_INCOME_BONUS_2} gold/rnd", {Resource.WOOD: 5}, prerequisite = UpgradeId.BANK_INCOME_1),
        UpgradeId.BANK_UPKEEP: Upgrade("Barracks", "-1 upkeep/unit", {Resource.WOOD: 6}, prerequisite = UpgradeId.BANK_INCOME_1),
        UpgradeId.BANK_INCOME_3: Upgrade("Royal Mint", f"+{_BANK_INCOME_BONUS_3} gold/rnd", {Resource.GEMS: 1}, prerequisite = UpgradeId.BANK_INCOME_2),
        UpgradeId.BANK_UPKEEP_2: Upgrade("War Council", "-1 upkeep/unit", {Resource.GEMS: 1}, prerequisite = UpgradeId.BANK_UPKEEP),
    }
    DESCRIPTION = "Makes money, through capitalism.\n+7 gold/round"

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.BANK_INCOME_1:
                self._add_income(Resource.GOLD, _BANK_INCOME_BONUS_1)
            case UpgradeId.BANK_INCOME_2:
                self._add_income(Resource.GOLD, _BANK_INCOME_BONUS_2)
            case UpgradeId.BANK_UPKEEP:
                self.upkeep_discount = 1
            case UpgradeId.BANK_INCOME_3:
                self._add_income(Resource.GOLD, _BANK_INCOME_BONUS_3)
            case UpgradeId.BANK_UPKEEP_2:
                self.upkeep_discount += 1
            case _:
                super()._apply_upgrade_effect(upgrade)


_MILL_INCOME_BONUS_1 = 2
_MILL_INCOME_BONUS_2 = 2
_MILL_TRADE_BONUS = 6
_MILL_INCOME_BONUS_3 = 4
_MILL_TRADE_BONUS_2 = 10

class LumberMill(Building):
    KIND = BuildingKind.MILL
    COST = {Resource.WOOD: 4}
    BASE_RESOURCE_INCOME = {Resource.WOOD: 2}
    UPGRADES = {
        UpgradeId.MILL_INCOME_1: Upgrade("Sharp Saws", f"+{_MILL_INCOME_BONUS_1} wood/rnd", {Resource.WOOD: 4, Resource.IRON: 1}),
        UpgradeId.MILL_INCOME_2: Upgrade("Automated sawmill", f"+{_MILL_INCOME_BONUS_2} wood/rnd", {Resource.WOOD: 6, Resource.IRON: 2}, prerequisite = UpgradeId.MILL_INCOME_1),
        UpgradeId.MILL_TRADE: Upgrade("Timber Trade", f"+{_MILL_TRADE_BONUS} gold/rnd", {Resource.WOOD: 5}, prerequisite = UpgradeId.MILL_INCOME_1),
        UpgradeId.MILL_INCOME_3: Upgrade("Giant Sequoias", f"+{_MILL_INCOME_BONUS_3} wood/rnd", {Resource.GEMS: 1}, prerequisite = UpgradeId.MILL_INCOME_2),
        UpgradeId.MILL_TRADE_2: Upgrade("Trade Guild", f"+{_MILL_TRADE_BONUS_2} gold/rnd", {Resource.GEMS: 1}, prerequisite = UpgradeId.MILL_TRADE),
    }
    DESCRIPTION = "Deforestation to keep the kingdom's wood reserves high.\n+2 wood/round"

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.MILL_INCOME_1:
                self._add_income(Resource.WOOD, _MILL_INCOME_BONUS_1)
            case UpgradeId.MILL_INCOME_2:
                self._add_income(Resource.WOOD, _MILL_INCOME_BONUS_2)
            case UpgradeId.MILL_TRADE:
                self._add_income(Resource.GOLD, _MILL_TRADE_BONUS)
            case UpgradeId.MILL_INCOME_3:
                self._add_income(Resource.WOOD, _MILL_INCOME_BONUS_3)
            case UpgradeId.MILL_TRADE_2:
                self._add_income(Resource.GOLD, _MILL_TRADE_BONUS_2)
            case _:
                super()._apply_upgrade_effect(upgrade)


_MINE_INCOME_BONUS_1 = 2
_MINE_INCOME_BONUS_2 = 1
_MINE_GOLD_BONUS = 6
_MINE_INCOME_BONUS_3 = 1
_MINE_GOLD_BONUS_2 = 10

class Mine(Building):
    KIND = BuildingKind.MINE
    COST = {Resource.WOOD: 6}
    BASE_RESOURCE_INCOME = {Resource.IRON: 2}
    UPGRADES = {
        UpgradeId.MINE_INCOME_1: Upgrade("Deep Shaft", f"+{_MINE_INCOME_BONUS_1} iron/rnd", {Resource.WOOD: 4, Resource.IRON: 2}),
        UpgradeId.MINE_INCOME_2: Upgrade("Rail Carts", f"+{_MINE_INCOME_BONUS_2} gems/rnd", {Resource.WOOD: 6, Resource.IRON: 3}, prerequisite = UpgradeId.MINE_INCOME_1),
        UpgradeId.MINE_GOLD: Upgrade("Gold Vein", f"+{_MINE_GOLD_BONUS} gold/rnd", {Resource.WOOD: 5}, prerequisite = UpgradeId.MINE_INCOME_1),
        UpgradeId.MINE_INCOME_3: Upgrade("Crystal Cave", f"+{_MINE_INCOME_BONUS_3} gems/rnd", {Resource.GEMS: 2}, prerequisite = UpgradeId.MINE_INCOME_2),
        UpgradeId.MINE_GOLD_2: Upgrade("Mother Lode", f"+{_MINE_GOLD_BONUS_2} gold/rnd", {Resource.GEMS: 1}, prerequisite = UpgradeId.MINE_GOLD),
    }
    DESCRIPTION = "Sticks and stones may break my bones, but iron...\n+2 iron/round"

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.MINE_INCOME_1:
                self._add_income(Resource.IRON, _MINE_INCOME_BONUS_1)
            case UpgradeId.MINE_INCOME_2:
                self._add_income(Resource.GEMS, _MINE_INCOME_BONUS_2)
            case UpgradeId.MINE_GOLD:
                self._add_income(Resource.GOLD, _MINE_GOLD_BONUS)
            case UpgradeId.MINE_INCOME_3:
                self._add_income(Resource.GEMS, _MINE_INCOME_BONUS_3)
            case UpgradeId.MINE_GOLD_2:
                self._add_income(Resource.GOLD, _MINE_GOLD_BONUS_2)
            case _:
                super()._apply_upgrade_effect(upgrade)


BUILDING_TYPES: dict[BuildingKind, type[Building]] = {Bank.KIND: Bank, LumberMill.KIND: LumberMill, Mine.KIND: Mine}
