from .fighter import Fighter
from .unit import Unit, UnitType

UNIT_TYPES: dict[UnitType, type[Unit]] = {Fighter.unit_type: Fighter}
