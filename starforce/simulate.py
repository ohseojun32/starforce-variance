"""몬테카를로 시뮬레이션: 단계별 비용 분포, 편차 범위·중앙값, 예산별 달성률."""
from __future__ import annotations

import numpy as np

from .model import SCOPES, analyze, soft_pity_prob, stage_inputs


def simulate_stages(level: int = 200, price: float = 5.0, scope: str | None = None,
                    event: str = "none", protect: bool = False,
                    n: int = 200_000, seed: int = 2026, start: float = 1.0) -> np.ndarray:
    """단계별 비용 표본 (shape: 7 × n, 억). scope=None이면 현행."""
    rng = np.random.default_rng(seed)
    idx = SCOPES[scope] if scope else ()
    alpha = analyze(level, price, scope, event, protect, start).alpha if scope else 1.0
    P, C, EXTRA, q, R = stage_inputs(level, price, event, protect)
    out = np.zeros((len(P), n))
    for k in range(len(P)):
        p, c = P[k], C[k]
        if k in idx:
            g = np.zeros(n, dtype=int)
            alive = np.ones(n, dtype=bool)
            f = 0
            while alive.any():
                g[alive] += 1
                succ = alive & (rng.random(n) < soft_pity_prob(p, f, start))
                alive &= ~succ
                f += 1
            c *= alpha
        else:
            g = rng.geometric(p, n)
        b = rng.binomial(g - 1, q[k])
        out[k] = (c + EXTRA[k]) * g + R[k] * b
    return out


def simulate(level: int = 200, price: float = 5.0, scope: str | None = None,
             event: str = "none", protect: bool = False, n: int = 200_000, seed: int = 2026,
             start: float = 1.0) -> np.ndarray:
    """완료 경로 n개의 15→22성 총비용(억)."""
    return simulate_stages(level, price, scope, event, protect, n, seed, start).sum(axis=0)


def spread(samples: np.ndarray, lo: float = 10, hi: float = 90) -> np.ndarray:
    """표본 행마다 (하한, 중앙값, 상한) 백분위수. shape: rows × 3."""
    return np.percentile(samples, [lo, 50, hi], axis=-1).T


def summarize(total: np.ndarray) -> dict[str, float]:
    p10, p50, p90, p99 = np.percentile(total, [10, 50, 90, 99])
    cvar95 = total[total >= np.percentile(total, 95)].mean()
    return {"mean": total.mean(), "sd": total.std(), "p10": p10, "p50": p50,
            "p90": p90, "p99": p99, "cvar95": cvar95}


def attainment(total: np.ndarray, budgets) -> np.ndarray:
    """예산 안에서 22성을 완료할 확률(%)."""
    return np.array([(total <= b).mean() * 100 for b in budgets])

