from .fighter import Fighter
from .mage import Mage
from .ranger import Ranger
from .tank import Tank
from .unit import Unit, UnitType

UNIT_TYPES: dict[UnitType, type[Unit]] = {
    Fighter.unit_type: Fighter,
    Tank.unit_type: Tank,
    Mage.unit_type: Mage,
    Ranger.unit_type: Ranger,
}
