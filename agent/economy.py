"""Market price model, mirrored from the environment.

Lets the agent reason about the revenue of a *batch* sale rather than just the
current quoted price: dumping N units walks the price down, so marginal revenue
is what matters when deciding how much to sell and when.
"""

import math

from agent.config import HINGE_GAIN, MARKET_PARAMS, PRICE_FLOOR


def shape(func, x, T=None):
    x = max(0.0, x)
    if func == "linear":
        return x
    if func == "sq":
        return x * x
    if func == "sqrt":
        return math.sqrt(x)
    if func == "log":
        return math.log(1.0 + x)
    if func == "log10":
        return math.log10(1.0 + x)
    if func == "hinge":
        if not T or T <= 0:
            return x
        u = x / T
        return u + HINGE_GAIN * max(0.0, u - 1.0) ** 2
    return x


def market_price(item, inventory, params=None):
    """Quoted price for `item` at a given market inventory. Mirrors the env."""
    p = (params or MARKET_PARAMS)[item]
    base, I0, T = p["base"], p["I0"], p["T"]
    if inventory < I0:
        f = p["below_func"]
        amp = p["below_target"] * base / shape(f, T, T)
        price = base + amp * shape(f, I0 - inventory, T)
    else:
        f = p["above_func"]
        amp = p["above_target"] * base / shape(f, T, T)
        price = base - amp * shape(f, inventory - I0, T)
    return max(PRICE_FLOOR, int(round(price)))


def sell_revenue(item, inventory, n, params=None):
    """Revenue from selling `n` units one at a time, price re-quoted each unit.

    Ignores the opponent's concurrent orders (unobservable), so this is an
    upper bound when both players dump the same product on the same turn.
    """
    total = 0
    inv = inventory
    for _ in range(max(0, n)):
        price = market_price(item, inv, params)
        total += price
        if price > PRICE_FLOOR:
            inv += 1
    return total


def marginal_price_after(item, inventory, n, params=None):
    """Price the (n+1)-th unit would fetch. Used to decide when to stop selling."""
    return market_price(item, inventory + max(0, n), params)
