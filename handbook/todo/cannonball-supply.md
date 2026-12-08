# Cannonball supply

## Iron Works (town key I)

- [x] Renamed the cannonball shop to the Iron Works; key I replaces B. Module `town/ironworks.py` (rules),
      `town/ironworks_screen.py` (screen), `town/cannonball_db.py` (purchases).
- [x] Sells cannons (`ironworks.cannon_price` in zoid6.json, default 50) and cannonballs (`ironworks.cannonball_price`, default 2).
      Each purchase charges the bank first; a refused charge changes nothing.
- [x] Cannons come with balls at fort build (`fort.cannonballs_per_cannon`, default 0).
- [ ] Install balls into a fort from the island menu (`cannonball_db.install_balls`; no menu entry yet).
- [ ] Cannon install brings its balls (not yet).
- [ ] Live check in a connected session.
