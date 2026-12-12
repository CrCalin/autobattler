# Units

[`Unit`](./unit.py) handles the common movement, targeting, and combat logic. [`Fighter`](./fighter.py), [`Tank`](./tank.py), [`Mage`](./mage.py) and [`Ranger`](./ranger.py) define their own stats and upgrade effects. The Mage also has its own `attack()`, for the area of effect damage and for healing allies.
