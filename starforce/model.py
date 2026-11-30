"""스타포스 15→22성 강화 비용 모델 (해석해).

현행 규칙: 실패해도 단계 유지, 파괴되면 직전 성수로 복구(장비 + 메소).
현행: 시도마다 성공 확률이 일정하므로 단계 k의 시도 횟수 G_k는 기하분포.
천장안: 누적 실패 횟수별 성공 확률로 G_k의 분포를 정확히 계산한다.
두 경우 모두 파괴 횟수 B_k | G_k ~ Bin(G_k - 1, q_k).
소프트 천장: 실패(파괴 포함)가 round(start/p)회 쌓인 다음 시도부터 실패마다 성공률이 p씩 오른다.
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

# 썬데이 메이플: (파괴 확률 배율, 시도비 배율). 파괴 감소는 21성 이하 강화에 적용
EVENTS = {"none": (1.0, 1.0), "destroy": (0.7, 1.0), "cost": (1.0, 0.7), "shining": (0.7, 0.7)}


def attempt_cost(level: int, stage: int) -> float:
    """1회 강화 시도비 (억 메소). 넥슨 공식 산식이 아닌 추정 산식."""
    return (1000 + level**3 * (stage + 1) ** 2.7 / COST_DENOM.get(stage, 200)) / 1e8


def soft_pity_prob(p: float, fails: int, start: float = 1.0) -> float:
    """실패 fails회 뒤 다음 시도의 성공 확률.

    실패가 round(start/p)회 쌓인 다음 시도부터 실패마다 성공률이 p씩 오른다.
    예) start=2: 31.5% 구간은 6회 실패 후 7번째 시도, 15.75% 구간은 13회 실패 후 14번째 시도부터 보정.
    """
    m = round(start / p)
    return min(1.0, p + max(0, fails - m + 1) * p)


def geometric_moments(p: float) -> tuple[float, float]:
    """현행 시도 횟수의 평균과 분산."""
    return 1 / p, (1 - p) / p**2


def soft_pity_moments(p: float, start: float = 1.0, tol: float = 1e-14) -> tuple[float, float]:
    """소프트 천장 시도 횟수의 정확한 평균과 분산."""
    surv, e1, e2, f = 1.0, 0.0, 0.0, 0
    while surv > tol:
        sp = soft_pity_prob(p, f, start)
        g = f + 1
        e1 += g * surv * sp
        e2 += g * g * surv * sp
        surv *= 1 - sp
        f += 1
    return e1, e2 - e1 * e1


def stage_inputs(level: int, price: float, event: str = "none", protect: bool = False):
    """단계별 (성공 확률, 보정 대상 시도비, 파괴 방지 추가비, 실패 중 파괴 비율, 복구비)."""
    dm, cm = EVENTS[event]
    base = np.array([attempt_cost(level, s) for s in STAGES])
    prot = np.array([protect and k in PROTECT_STAGES for k in range(7)])
    d = np.where(prot, 0.0, DESTROY * dm)
    return SUCCESS, base * cm, np.where(prot, 2 * base, 0.0), d / (1 - SUCCESS), RECOVERY_COPIES * price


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
    sink: tuple[float, float] = (0.0, 0.0)     # 시도비로 소각되는 메소 (현행, 개선), 완료 경로당
    copies: tuple[float, float] = (0.0, 0.0)   # 복구용 장비 소모 개수 (현행, 개선)

    @property
    def total_mean(self) -> float:
        return float(self.base_mean.sum())

    @property
    def total_sd(self) -> tuple[float, float]:
        return float(np.sqrt(self.base_var.sum())), float(np.sqrt(self.imp_var.sum()))


PROTECT_STAGES = (0, 1, 2)  # 15→16, 16→17, 17→18성 파괴 방지 (기본 시도비의 200% 추가)


def analyze(level: int = 200, price: float = 5.0, scope: str | tuple[int, ...] = "all",
            event: str = "none", protect: bool = False, start: float = 1.0) -> Result:
    """레벨, 장비 시세(억), 천장 적용 구간을 받아 현행과 개선안을 계산한다.

    개선안의 시도비 배율 alpha는 같은 이벤트 조건에서 15→22성 기대 총비용이 현행과 같도록 정한다.
    """
    idx = SCOPES[scope] if isinstance(scope, str) else tuple(scope)
    p, c, extra, q, r = stage_inputs(level, price, event, protect)

    base = [stage_cost_moments(c[k] + extra[k], r[k], q[k], *geometric_moments(p[k])) for k in range(7)]
    soft = [soft_pity_moments(p[k], start) if k in idx else geometric_moments(p[k]) for k in range(7)]

    target = sum(m for m, _ in base)
    fixed = sum(extra[k] * soft[k][0] + r[k] * q[k] * (soft[k][0] - 1) for k in range(7))
    rest = sum(c[k] * soft[k][0] for k in range(7) if k not in idx)
    alpha = (target - fixed - rest) / sum(c[k] * soft[k][0] for k in idx)

    imp = [stage_cost_moments(c[k] * (alpha if k in idx else 1) + extra[k], r[k], q[k], *soft[k]) for k in range(7)]
    eg0 = np.array([1 / x for x in p])
    eg1 = np.array([s[0] for s in soft])
    a_vec = np.array([alpha if k in idx else 1.0 for k in range(7)])
    return Result(
        level=level, price=price, scope=idx, alpha=float(alpha),
        base_mean=np.array([m for m, _ in base]), base_var=np.array([v for _, v in base]),
        imp_mean=np.array([m for m, _ in imp]), imp_var=np.array([v for _, v in imp]),
        sink=(float(((c + extra) * eg0).sum()), float(((a_vec * c + extra) * eg1).sum())),
        copies=(float((RECOVERY_COPIES * q * (eg0 - 1)).sum()), float((RECOVERY_COPIES * q * (eg1 - 1)).sum())),
    )


def variance_share(res: Result) -> np.ndarray:
    """현행 총분산에서 각 단계가 차지하는 비율(%)."""
    return res.base_var / res.base_var.sum() * 100
