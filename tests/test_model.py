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


@pytest.mark.parametrize("event", ["destroy", "cost", "shining"])
def test_events_lower_mean_and_preserve_it(event):
    base = analyze(200, 5, "all").total_mean
    res = analyze(200, 5, "all", event)
    assert res.total_mean < base
    assert res.imp_mean.sum() == pytest.approx(res.total_mean, rel=1e-9)


def test_spread_narrows_with_soft_pity():
    from starforce import simulate, spread
    c = spread(simulate(200, 5, None, n=50_000, seed=3))
    i = spread(simulate(200, 5, "all", n=50_000, seed=4))
    assert (i[2] - i[0]) < (c[2] - c[0])


@pytest.mark.parametrize("protect", [False, True])
def test_protect_preserves_mean_and_removes_low_destroys(protect):
    res = analyze(200, 5, "all", protect=protect)
    assert res.imp_mean.sum() == pytest.approx(res.total_mean, rel=1e-9)
    if protect:
        assert res.total_mean > analyze(200, 5, "all").total_mean


def test_sink_and_copies_reference():
    res = analyze(200, 5, "all")
    assert res.sink[0] == pytest.approx(92.4, abs=0.1)
    assert res.sink[1] == pytest.approx(99.4, abs=0.1)
    assert res.copies[1] < res.copies[0]



def test_sink_sensitivity_scales_linearly():
    from starforce import sink_change, total_sink_sensitivity
    d = sink_change()
    assert d == pytest.approx(7.6, abs=0.1)
    sens = total_sink_sensitivity((0.5,))
    assert sens[0.5] == pytest.approx(d / 2)


@pytest.mark.parametrize("start", [1.0, 1.5, 2.0])
def test_start_preserves_mean(start):
    res = analyze(200, 5, "all", start=start)
    assert res.imp_mean.sum() == pytest.approx(res.total_mean, rel=1e-9)


def test_later_start_means_smaller_multiplier():
    a = [analyze(200, 5, "all", start=s).alpha for s in (1.0, 1.5, 2.0)]
    assert a[0] > a[1] > a[2] > 1
    assert a[2] == pytest.approx(1.099, abs=1e-3)


def test_start_rounding_first_boosted_attempt():
    from starforce.model import soft_pity_prob
    # 2/p: 31.5% 구간은 6회 실패 후 7번째, 15.75% 구간은 13회 실패 후 14번째 시도부터 보정
    assert soft_pity_prob(0.315, 5, 2.0) == pytest.approx(0.315)
    assert soft_pity_prob(0.315, 6, 2.0) == pytest.approx(0.63)
    assert soft_pity_prob(0.1575, 12, 2.0) == pytest.approx(0.1575)
    assert soft_pity_prob(0.1575, 13, 2.0) == pytest.approx(0.315)
