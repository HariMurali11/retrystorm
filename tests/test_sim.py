from dataclasses import replace

import pytest

from retrystorm import Config, erlang_c_wait, simulate

STEADY = Config(timeout=1e9, retries=0, slow_factor=1.0)


@pytest.mark.parametrize("rate", [50, 70, 85])
def test_queue_wait_matches_erlang_c(rate):
    config = replace(STEADY, rate=rate, duration=3000)
    waits = simulate(config, seed=1).waits
    expected = erlang_c_wait(rate, config.service, config.workers)
    assert sum(waits) / len(waits) == pytest.approx(expected, rel=0.15, abs=0.001)


def test_same_seed_same_result():
    assert simulate(Config(), 3).goodput == simulate(Config(), 3).goodput


def test_retry_budget_caps_amplification():
    result = simulate(Config(budget=0.1))
    assert result.amplification <= 1.1 + 10 / result.offered


def test_no_retries_means_one_attempt_each():
    assert simulate(Config(retries=0)).amplification == 1.0


def test_naive_retries_stay_down_after_the_trigger_ends():
    config = Config()
    assert simulate(config).recovery_seconds(config) is None
    budget = replace(config, budget=0.1)
    assert simulate(budget).recovery_seconds(budget) is not None
