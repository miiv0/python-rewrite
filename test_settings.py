from settings import HORIZON, SIMULATED_PATHS, RANDOM_SEED

horizon = HORIZON
sim = SIMULATED_PATHS
seed = RANDOM_SEED

def test_check_values():
    assert horizon > 0