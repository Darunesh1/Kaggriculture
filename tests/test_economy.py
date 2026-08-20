from kaggle_environments.envs.kaggriculture import kaggriculture as env

from agent.config import MARKET_I0, PRODUCTS
from agent.economy import market_price, sell_revenue


def test_price_matches_env_across_curve():
    for item in PRODUCTS:
        T = env.MARKET_PARAMS[item]["T"]
        for offset in (-3 * T, -T, -1, 0, 1, T, 2 * T, 5 * T):
            inv = MARKET_I0 + offset
            assert market_price(item, inv) == env.market_price(item, inv), (item, inv)


def test_documented_reference_prices():
    """The published price table -- a canary for silent re-tuning upstream."""
    expected = {
        "WHEAT": (45, 20), "CARROT": (70, 10), "TOMATO": (84, 24),
        "STRAWBERRY": (204, 1), "MELON": (300, 1), "EGG": (70, 40),
        "MILK": (256, 1), "WOOL": (240, 1), "FERTILIZER": (140, 60),
    }
    for item, (below, above) in expected.items():
        T = env.MARKET_PARAMS[item]["T"]
        assert market_price(item, MARKET_I0 - T) == below
        assert market_price(item, MARKET_I0 + T) == above


def test_sell_revenue_is_concave():
    """Each extra unit sold is worth no more than the one before it."""
    marginals = [sell_revenue("MELON", MARKET_I0, n + 1) - sell_revenue("MELON", MARKET_I0, n)
                 for n in range(40)]
    assert all(b <= a for a, b in zip(marginals, marginals[1:], strict=False))
