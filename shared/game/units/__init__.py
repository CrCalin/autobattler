from .fighter import Fighter
from .tank import Tank
from .unit import Unit, UnitType

UNIT_TYPES: dict[UnitType, type[Unit]] = {Fighter.unit_type: Fighter, Tank.unit_type: Tank}
