"""몬테카를로 시뮬레이션: 분포 지표(P99, CVaR)와 예산별 달성률."""
from __future__ import annotations

import numpy as np

from .model import (DESTROY, RECOVERY_COPIES, STAGES, SUCCESS, SCOPES,
                    analyze, attempt_cost, soft_pity_prob)


def simulate(level: int = 200, price: float = 5.0, scope: str | None = None,
             n: int = 200_000, seed: int = 2026) -> np.ndarray:
    """완료 경로 n개의 15→22성 총비용(억)을 반환한다. scope=None이면 현행."""
    rng = np.random.default_rng(seed)
    idx = SCOPES[scope] if scope else ()
    alpha = analyze(level, price, scope).alpha if scope else 1.0
    q = DESTROY / (1 - SUCCESS)
    total = np.zeros(n)
    for k, s in enumerate(STAGES):
        p = SUCCESS[k]
        if k in idx:
            g = np.zeros(n, dtype=int)
            alive = np.ones(n, dtype=bool)
            f = 0
            while alive.any():
                g[alive] += 1
                succ = alive & (rng.random(n) < soft_pity_prob(p, f))
                alive &= ~succ
                f += 1
            c = alpha * attempt_cost(level, s)
        else:
            g = rng.geometric(p, n)
            c = attempt_cost(level, s)
        b = rng.binomial(g - 1, q[k])
        total += c * g + RECOVERY_COPIES[k] * price * b
    return total


def summarize(total: np.ndarray) -> dict[str, float]:
    p10, p50, p90, p99 = np.percentile(total, [10, 50, 90, 99])
    cvar95 = total[total >= np.percentile(total, 95)].mean()
    return {"mean": total.mean(), "sd": total.std(), "p10": p10, "p50": p50,
            "p90": p90, "p99": p99, "cvar95": cvar95}


def attainment(total: np.ndarray, budgets) -> np.ndarray:
    """예산 안에서 22성을 완료할 확률(%)."""
    return np.array([(total <= b).mean() * 100 for b in budgets])
