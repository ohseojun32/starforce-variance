import numpy as np
import pytest

from starforce import analyze, simulate, summarize, variance_share
from starforce.model import attempt_cost, soft_pity_moments


def test_attempt_cost_matches_client_values():
    # 강화 창 금액 (200제): 17→18, 18→19, 19→20
    assert attempt_cost(200, 17) * 1e8 == pytest.approx(130_688_600, rel=1e-4)
    assert attempt_cost(200, 18) * 1e8 == pytest.approx(324_061_900, rel=1e-4)
    assert attempt_cost(200, 19) * 1e8 == pytest.approx(578_974_200, rel=1e-4)


def test_baseline_reference_scenario():
    res = analyze(200, 5, "all")
    assert res.total_mean == pytest.approx(117.978, abs=1e-2)
    assert res.total_sd[0] == pytest.approx(57.195, abs=1e-2)
    assert res.alpha == pytest.approx(1.3932, abs=1e-3)


@pytest.mark.parametrize("level", [150, 180, 200, 250])
@pytest.mark.parametrize("price", [0, 5, 10, 30])
@pytest.mark.parametrize("scope", ["all", "two", "low"])
def test_mean_is_preserved_and_sd_drops(level, price, scope):
    res = analyze(level, price, scope)
    assert res.imp_mean.sum() == pytest.approx(res.total_mean, rel=1e-9)
    assert res.total_sd[1] < res.total_sd[0]
    assert res.alpha > 1


def test_two_stages_dominate_variance():
    share = variance_share(analyze(200, 5))
    assert share[4] + share[6] == pytest.approx(79.4, abs=0.2)


def test_soft_pity_moments_terminate():
    eg, vg = soft_pity_moments(0.1575)
    assert 1 < eg < 1 / 0.1575 and vg > 0


def test_monte_carlo_matches_analytic():
    res = analyze(200, 5, "all")
    s0 = summarize(simulate(200, 5, None, n=100_000, seed=1))
    s1 = summarize(simulate(200, 5, "all", n=100_000, seed=2))
    assert s0["mean"] == pytest.approx(res.total_mean, rel=0.01)
    assert s0["sd"] == pytest.approx(res.total_sd[0], rel=0.02)
    assert s1["mean"] == pytest.approx(res.total_mean, rel=0.01)
    assert s1["sd"] == pytest.approx(res.total_sd[1], rel=0.02)
