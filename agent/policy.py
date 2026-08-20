"""Baseline v1 policy: single-farmer carrot loop on a compact block of plots.

Deliberately simple. It exists to be a *measurable* opponent for everything that
comes after -- see notes/experiments.md for the strategy backlog (hired hands,
animals + fertilizer income, land expansion, melon timing).

Carrot is the baseline crop: a 4-day cycle costing ~6 farmer actions returns
3 units at a $35 base, the best coins-per-action of the one-time crops before
fertilizer enters the picture.
"""

from agent.config import CROPS, MAX_MARKET_ORDERS_PER_TURN, PRODUCTS

CROP = "CARROT"

# One farmer sustains roughly this many plots: each carrot plot needs ~1.5
# actions/day (water, plus amortised plant/harvest) and movement eats the rest
# of the 24-turn day.
MAX_PLOTS = 9

# Never dump a product below this fraction of its base price; hold it instead.
# Only relevant once volumes are large enough to walk a price down.
MIN_PRICE_FRACTION = 0.0


def _plots(board_size):
    """Compact block of tiles in the starting (NW) quadrant, nearest the spawn."""
    half = board_size // 2
    spawn = (half - 1, half - 1)
    candidates = [(x, y) for y in range(half) for x in range(half)]
    candidates.sort(key=lambda p: (abs(p[0] - spawn[0]) + abs(p[1] - spawn[1]), p))
    return candidates[:MAX_PLOTS]


def _step_toward(src, dst):
    sx, sy = src
    dx, dy = dst
    if sx < dx:
        return "EAST"
    if sx > dx:
        return "WEST"
    if sy < dy:
        return "SOUTH"
    if sy > dy:
        return "NORTH"
    return None


def _tile_task(tile, day, seeds):
    """(priority, action) for a tile, or None. Lower priority number acts first."""
    if isinstance(tile, dict) and tile.get("kind") == "WEED":
        return (3, ["DIG"])
    if isinstance(tile, dict) and tile.get("kind") == "PLANT":
        crop = tile["crop"]
        spec = CROPS.get(crop)
        if spec is None:
            return None
        age = day - tile["planted_day"]
        if tile.get("yield_units", 0) > 0 and age >= spec["max_yield_day"]:
            return (0, ["HARVEST"])
        if not tile.get("watered_today", False):
            return (1, ["WATER"])
        return None
    if tile is None and seeds.get(CROP, 0) > 0:
        return (2, ["PLANT", CROP])
    return None


def _market_orders(farm, private, prices):
    """Sell shed produce, then top up the seed buffer. Capped at the per-turn limit."""
    orders = []
    shed = private.get("shed", {}) or {}
    seeds = private.get("seeds", {}) or {}

    for item in PRODUCTS:
        n = shed.get(item, 0)
        if n <= 0:
            continue
        price = prices.get(item, 0)
        if price <= 0:
            continue
        orders.append(["SELL", item, n])

    # Keep enough seed on hand to fill every plot that could come free, but do
    # not tie up money we might need later.
    want = max(0, MAX_PLOTS - seeds.get(CROP, 0))
    cost = CROPS[CROP]["seed"]
    affordable = int(farm["money"] // cost)
    n_buy = min(want, affordable)
    if n_buy > 0:
        orders.append(["BUY_SEED", CROP, n_buy])

    return orders[:MAX_MARKET_ORDERS_PER_TURN]


def act(obs):
    """Return the action dict for this turn."""
    farms = obs.get("farms") or []
    player = obs.get("player", 0)
    if player >= len(farms):
        return {"farmer": ["PASS"], "hands": [], "market": []}

    farm = farms[player]
    private = obs.get("private", {}) or {}
    day = obs.get("day", 0)
    tiles = farm["tiles"]
    board_size = len(tiles)
    seeds = private.get("seeds", {}) or {}
    prices = (obs.get("market", {}) or {}).get("prices", {}) or {}

    market = _market_orders(farm, private, prices)

    pos = tuple(farm["farmer"])
    best = None
    for (x, y) in _plots(board_size):
        task = _tile_task(tiles[y][x], day, seeds)
        if task is None:
            continue
        priority, action = task
        dist = abs(x - pos[0]) + abs(y - pos[1])
        key = (priority, dist)
        if best is None or key < best[0]:
            best = (key, (x, y), action)

    if best is None:
        return {"farmer": ["PASS"], "hands": [], "market": market}

    _, target, action = best
    if target == pos:
        farmer = action
    else:
        farmer = [_step_toward(pos, target)]

    return {"farmer": farmer, "hands": [], "market": market}
