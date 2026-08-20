"""agent/config.py is a hand-copy of the environment's constants.

If the environment is updated upstream, this test fails loudly rather than the
agent quietly planning against stale numbers.
"""

from kaggle_environments.envs.kaggriculture import kaggriculture as env

from agent import config


def test_crops_match():
    assert config.CROPS == env.CROPS


def test_animals_match():
    assert config.ANIMALS == env.ANIMALS


def test_products_match():
    assert config.PRODUCTS == env.PRODUCTS


def test_market_params_match():
    assert config.MARKET_PARAMS == env.MARKET_PARAMS
    assert config.MARKET_I0 == env.MARKET_I0
    assert config.PRICE_FLOOR == env.PRICE_FLOOR
    assert config.HINGE_GAIN == env.HINGE_GAIN


def test_configuration_defaults_match():
    spec = env.specification["configuration"]
    assert spec["turnsPerDay"]["default"] == config.TURNS_PER_DAY
    assert spec["boardSize"]["default"] == config.BOARD_SIZE
    assert spec["shedCapacity"]["default"] == config.SHED_CAPACITY
    assert spec["startingMoney"]["default"] == config.STARTING_MONEY
    assert spec["maxMarketOrdersPerTurn"]["default"] == config.MAX_MARKET_ORDERS_PER_TURN
