"""메소 소각 변화량 추정.

공개된 데이터로는 게임 전체 메소 소각에서 스타포스가 차지하는 비중을 알 수 없다.
그래서 그 비중 s를 매개변수로 두고, 완료 경로 수가 그대로라는 가정에서
전체 소각 변화율 = s × (경로당 스타포스 소각 변화율) 로 민감도를 계산한다.
"""
from __future__ import annotations

from .model import analyze


def sink_change(level: int = 200, price: float = 5.0, scope: str = "all",
                event: str = "none", protect: bool = False, start: float = 1.0) -> float:
    """완료 경로당 시도비 메소 소각 변화율 (%)."""
    res = analyze(level, price, scope, event, protect, start)
    return (res.sink[1] / res.sink[0] - 1) * 100


def total_sink_sensitivity(shares=(0.2, 0.4, 0.6), **kw) -> dict[float, float]:
    """스타포스 소각 비중 s별 전체 메소 소각 변화율 (%)."""
    d = sink_change(**kw)
    return {s: s * d for s in shares}
