from enum import Enum
from typing import ClassVar
from collections.abc import Sequence

from .player_state import Resource
from .upgrade import Upgrade, UpgradeId


class BuildingKind(Enum):
    BANK = "bank"
    MILL = "mill"
    MINE = "mine"


# ClassVar means static class variable
class Building:
    KIND: ClassVar[BuildingKind]
    COST: ClassVar[dict[Resource, int]]
    BASE_RESOURCE_INCOME: ClassVar[dict[Resource, int]] = {}
    UPGRADES: ClassVar[dict[UpgradeId, Upgrade]] = {}
    DESCRIPTION: ClassVar[str] = ""

    def __init__(self) -> None:
        self.upgrades: list[UpgradeId] = []
        self.income: dict[Resource, int] = dict(self.BASE_RESOURCE_INCOME)

    @property
    def level(self) -> int:
        return 1 + len(self.upgrades)

    def available_upgrades(self) -> dict[UpgradeId, Upgrade]:
        last_upgrade = self.upgrades[-1] if self.upgrades else None
        return {
            key: upgrade
            for key, upgrade in self.UPGRADES.items()
            if upgrade.prerequisite is last_upgrade and key not in self.upgrades
        }

    def apply_upgrades(self, upgrades: Sequence[UpgradeId]) -> None:
        for upgrade in upgrades:
            if upgrade not in self.available_upgrades():
                raise ValueError(f"{upgrade.name} is unavailable for {self.KIND.name}")
            self._apply_upgrade_effect(upgrade)
            self.upgrades.append(upgrade)

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        raise ValueError(f"{upgrade.name} has no effect defined for {self.KIND.name}")

    def _add_income(self, resource: Resource, amount: int) -> None:
        self.income[resource] = self.income.get(resource, 0) + amount

    def stat_lines(self) -> list[str]:
        ret_list: list[str] = []
        for resource, num_generated in self.income.items():
            ret_list.append(f"{num_generated} {resource.name}/round")
        return ret_list


_BANK_INCOME_BONUS_1 = 6
_BANK_INCOME_BONUS_2 = 8

class Bank(Building):
    KIND = BuildingKind.BANK
    COST = {Resource.WOOD: 3}
    BASE_RESOURCE_INCOME = {Resource.GOLD: 7}
    UPGRADES = {
        UpgradeId.BANK_INCOME_1: Upgrade("Vault", f"+{_BANK_INCOME_BONUS_1} gold/rnd", {Resource.WOOD: 3}),
        UpgradeId.BANK_INCOME_2: Upgrade("Treasury", f"+{_BANK_INCOME_BONUS_2} gold/rnd", {Resource.WOOD: 5}, prerequisite = UpgradeId.BANK_INCOME_1),
    }
    DESCRIPTION = "Makes money, through capitalism.\n+7 gold/round"

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.BANK_INCOME_1:
                self._add_income(Resource.GOLD, _BANK_INCOME_BONUS_1)
            case UpgradeId.BANK_INCOME_2:
                self._add_income(Resource.GOLD, _BANK_INCOME_BONUS_2)
            case _:
                super()._apply_upgrade_effect(upgrade)


_MILL_INCOME_BONUS_1 = 2
_MILL_INCOME_BONUS_2 = 2

class LumberMill(Building):
    KIND = BuildingKind.MILL
    COST = {Resource.WOOD: 4}
    BASE_RESOURCE_INCOME = {Resource.WOOD: 2}
    UPGRADES = {
        UpgradeId.MILL_INCOME_1: Upgrade("Sharp Saws", f"+{_MILL_INCOME_BONUS_1} wood/rnd", {Resource.WOOD: 4, Resource.IRON: 1}),
        UpgradeId.MILL_INCOME_2: Upgrade("Automated sawmill", f"+{_MILL_INCOME_BONUS_2} wood/rnd", {Resource.WOOD: 6, Resource.IRON: 2}, prerequisite = UpgradeId.MILL_INCOME_1),
    }
    DESCRIPTION = "Deforestation to keep the kingdom's wood reserves high.\n+2 wood/round"

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.MILL_INCOME_1:
                self._add_income(Resource.WOOD, _MILL_INCOME_BONUS_1)
            case UpgradeId.MILL_INCOME_2:
                self._add_income(Resource.WOOD, _MILL_INCOME_BONUS_2)
            case _:
                super()._apply_upgrade_effect(upgrade)


_MINE_INCOME_BONUS_1 = 2
_MINE_INCOME_BONUS_2 = 1

class Mine(Building):
    KIND = BuildingKind.MINE
    COST = {Resource.WOOD: 6}
    BASE_RESOURCE_INCOME = {Resource.IRON: 2}
    UPGRADES = {
        UpgradeId.MINE_INCOME_1: Upgrade("Deep Shaft", f"+{_MINE_INCOME_BONUS_1} iron/rnd", {Resource.WOOD: 4, Resource.IRON: 2}),
        UpgradeId.MINE_INCOME_2: Upgrade("Rail Carts", f"+{_MINE_INCOME_BONUS_2} gems/rnd", {Resource.WOOD: 6, Resource.IRON: 3}, prerequisite = UpgradeId.MINE_INCOME_1),
    }
    DESCRIPTION = "Sticks and stones may break my bones, but iron...\n+2 iron/round"

    def _apply_upgrade_effect(self, upgrade: UpgradeId) -> None:
        match upgrade:
            case UpgradeId.MINE_INCOME_1:
                self._add_income(Resource.IRON, _MINE_INCOME_BONUS_1)
            case UpgradeId.MINE_INCOME_2:
                self._add_income(Resource.GEMS, _MINE_INCOME_BONUS_2)
            case _:
                super()._apply_upgrade_effect(upgrade)


BUILDING_TYPES: dict[BuildingKind, type[Building]] = {Bank.KIND: Bank, LumberMill.KIND: LumberMill, Mine.KIND: Mine}
