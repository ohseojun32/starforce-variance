"""스타포스 15→22성 강화 비용 모델 (해석해).

현행 규칙: 실패해도 단계 유지, 파괴되면 직전 성수로 복구(장비 + 메소).
단계 k의 시도 횟수 G_k는 기하분포, 파괴 횟수 B_k | G_k ~ Bin(G_k - 1, q_k).
소프트 천장: 실패(파괴 포함)가 round(1/p)회 쌓인 다음 시도부터 실패마다 성공률이 p씩 오른다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

STAGES = (15, 16, 17, 18, 19, 20, 21)  # 시도 시작 단계 (15→16 ... 21→22)

# 클라이언트 표시 확률 (2026년 11월 기준, 스타캐치 효과 상시 적용)
SUCCESS = np.array([0.315, 0.315, 0.1575, 0.1575, 0.1575, 0.315, 0.1575])
DESTROY = np.array([0.02055, 0.02055, 0.0674, 0.0674, 0.08425, 0.10275, 0.126375])

# 시도비 추정 산식의 분모 (기본 200)
COST_DENOM = {17: 150, 18: 70, 19: 45, 21: 125}

# 직전 성수 복구에 필요한 동일 장비 수 (파괴 시점 단계 기준)
RECOVERY_COPIES = np.array([1, 1, 1, 1, 2, 2, 3])

LEVELS = (150, 180, 200, 250)
SCOPES = {"all": tuple(range(7)), "two": (4, 6), "low": (0, 1, 2)}


def attempt_cost(level: int, stage: int) -> float:
    """1회 강화 시도비 (억 메소). 넥슨 공식 산식이 아닌 추정 산식."""
    return (1000 + level**3 * (stage + 1) ** 2.7 / COST_DENOM.get(stage, 200)) / 1e8


def soft_pity_prob(p: float, fails: int) -> float:
    """실패 fails회 뒤 다음 시도의 성공 확률."""
    m = round(1 / p)
    return min(1.0, p + max(0, fails - m + 1) * p)


def geometric_moments(p: float) -> tuple[float, float]:
    """현행 시도 횟수의 평균과 분산."""
    return 1 / p, (1 - p) / p**2


def soft_pity_moments(p: float, tol: float = 1e-14) -> tuple[float, float]:
    """소프트 천장 시도 횟수의 정확한 평균과 분산."""
    surv, e1, e2, f = 1.0, 0.0, 0.0, 0
    while surv > tol:
        sp = soft_pity_prob(p, f)
        g = f + 1
        e1 += g * surv * sp
        e2 += g * g * surv * sp
        surv *= 1 - sp
        f += 1
    return e1, e2 - e1 * e1


def stage_cost_moments(c: float, r: float, q: float, eg: float, vg: float) -> tuple[float, float]:
    """단계 비용 C = c*G + r*B 의 평균과 분산."""
    mean = c * eg + r * q * (eg - 1)
    var_b = (eg - 1) * q * (1 - q) + q * q * vg
    var = c * c * vg + r * r * var_b + 2 * c * r * q * vg
    return mean, var


@dataclass
class Result:
    level: int
    price: float
    scope: tuple[int, ...]
    alpha: float
    base_mean: np.ndarray = field(repr=False)
    base_var: np.ndarray = field(repr=False)
    imp_mean: np.ndarray = field(repr=False)
    imp_var: np.ndarray = field(repr=False)

    @property
    def total_mean(self) -> float:
        return float(self.base_mean.sum())

    @property
    def total_sd(self) -> tuple[float, float]:
        return float(np.sqrt(self.base_var.sum())), float(np.sqrt(self.imp_var.sum()))


def analyze(level: int = 200, price: float = 5.0, scope: str | tuple[int, ...] = "all") -> Result:
    """레벨, 장비 시세(억), 천장 적용 구간을 받아 현행과 개선안을 계산한다.

    개선안의 시도비 배율 alpha는 15→22성 기대 총비용이 현행과 같도록 정한다.
    """
    idx = SCOPES[scope] if isinstance(scope, str) else tuple(scope)
    p, q = SUCCESS, DESTROY / (1 - SUCCESS)
    c = np.array([attempt_cost(level, s) for s in STAGES])
    r = RECOVERY_COPIES * price

    base = [stage_cost_moments(c[k], r[k], q[k], *geometric_moments(p[k])) for k in range(7)]
    soft = [soft_pity_moments(p[k]) if k in idx else geometric_moments(p[k]) for k in range(7)]

    target = sum(m for m, _ in base)
    penalty = sum(r[k] * q[k] * (soft[k][0] - 1) for k in range(7))
    rest = sum(c[k] * soft[k][0] for k in range(7) if k not in idx)
    alpha = (target - penalty - rest) / sum(c[k] * soft[k][0] for k in idx)

    imp = [stage_cost_moments(c[k] * (alpha if k in idx else 1), r[k], q[k], *soft[k]) for k in range(7)]
    return Result(
        level=level, price=price, scope=idx, alpha=float(alpha),
        base_mean=np.array([m for m, _ in base]), base_var=np.array([v for _, v in base]),
        imp_mean=np.array([m for m, _ in imp]), imp_var=np.array([v for _, v in imp]),
    )


def variance_share(res: Result) -> np.ndarray:
    """현행 총분산에서 각 단계가 차지하는 비율(%)."""
    return res.base_var / res.base_var.sum() * 100
