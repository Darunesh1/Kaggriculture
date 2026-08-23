"""The agent must survive a full season without ever raising or stalling.

An exception inside an episode forfeits the game, so these are the tests that
actually protect the leaderboard rating.
"""

from kaggle_environments import make

import main as submission

VALID_UNIT_OPS = {
    "NORTH", "SOUTH", "EAST", "WEST", "PLANT", "WATER", "HARVEST", "FERTILIZE",
    "DIG", "BUILD_COOP", "BUILD_PASTURE", "PLACE", "FEED", "CARE",
    "COLLECT_FERTILIZER", "PICKUP", "DROP", "PASS",
}
VALID_MARKET_OPS = {"BUY_SEED", "BUY_ANIMAL", "BUY_PRODUCT", "SELL", "HIRE", "BUY_LAND"}


def _run(steps=240, seed=3, opponent="starter"):
    env = make("kaggriculture", configuration={"episodeSteps": steps, "seed": seed}, debug=True)
    env.run(["main.py", opponent])
    return env


def test_full_season_runs_clean():
    env = _run(steps=720)
    final = env.steps[-1]
    assert [s["status"] for s in final] == ["DONE", "DONE"]


def test_beats_starter_on_a_fixed_seed():
    env = _run(steps=720, seed=1)
    final = env.steps[-1]
    assert final[0]["reward"] > final[1]["reward"]


def test_action_shape_is_always_valid():
    """Walk a real episode and validate every action dict the agent emits."""
    env = make("kaggriculture", configuration={"episodeSteps": 240, "seed": 5}, debug=True)
    env.reset(2)
    for _ in range(60):
        obs = env.state[0]["observation"]
        action = submission.agent(obs)
        assert set(action) <= {"farmer", "hands", "market"}
        assert isinstance(action["farmer"], list) and action["farmer"]
        assert action["farmer"][0] in VALID_UNIT_OPS
        assert isinstance(action["hands"], list)
        assert len(action["market"]) <= 10
        for order in action["market"]:
            assert order[0] in VALID_MARKET_OPS
        env.step([action, {"farmer": ["PASS"], "hands": [], "market": []}])


def test_agent_never_raises_on_garbage_observation():
    for obs in ({}, {"player": 0}, {"player": 5, "farms": []}, {"player": 0, "farms": [None]}):
        assert submission.agent(obs) is not None
