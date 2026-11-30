"""명령줄 실행: python -m starforce --level 200 --price 5"""
import argparse

import matplotlib.pyplot as plt
import numpy as np

from .model import EVENTS, LEVELS, SCOPES, STAGES, analyze
from .plot import plot_attainment, plot_grid, plot_stages, plot_starts

N, SEED_CUR, SEED_PITY = 300_000, 11, 22   # README 표와 같은 반복 횟수·시드
BUDGETS = (60, 70, 80, 90, 100, 120, 160)


def compare(a):
    """README 결론표 재현. 몬테카를로 30만 회, 시드 현행 11 / 천장안 22."""
    from .simulate import attainment, simulate, summarize

    def row(name, scope, start):
        t = simulate(a.level, a.price, scope, a.event, a.protect, n=N,
                     seed=SEED_CUR if scope is None else SEED_PITY, start=start)
        s, att = summarize(t), attainment(t, BUDGETS)
        r = analyze(a.level, a.price, scope or "all", a.event, a.protect, start)
        mult = 1.0 if scope is None else r.alpha
        sink, cop = (r.sink[0], r.copies[0]) if scope is None else (r.sink[1], r.copies[1])
        return name, mult, s, att, sink, cop

    def show(title, rows):
        print(f"\n[{title}] {a.level}제·시세 {a.price:g}억·몬테카를로 {N:,}회·시드 {SEED_CUR}/{SEED_PITY}")
        print("안" + " " * 14 + "배율    표준편차   P99  CVaR95  " + "  ".join(f"{b}억" for b in BUDGETS) + "   소각  복구장비")
        for name, mult, s, att, sink, cop in rows:
            print(f"{name:<14} ×{mult:.3f} {s['sd']:>8.1f} {s['p99']:>6.1f} {s['cvar95']:>6.1f}  "
                  + " ".join(f"{x:>5.1f}" for x in att) + f"  {sink:>6.1f} {cop:>6.2f}")

    show("시작 시점 비교 (전 구간)", [row("현행", None, 1.0)] +
         [row(f"시작 {s:g}/p", "all", s) for s in (1.0, 1.5, 2.0)])
    show("적용 범위 비교 (시작 1/p)", [row("현행", None, 1.0), row("전 구간", "all", 1.0), row("두 구간", "two", 1.0)])


def main():
    ap = argparse.ArgumentParser(description="스타포스 단계별 기대비용: 현행 vs 편차 개선")
    ap.add_argument("--level", type=int, choices=LEVELS, default=200, help="장비 레벨")
    ap.add_argument("--price", type=float, default=5, help="장비 시세(억), 5억 단위 권장")
    ap.add_argument("--scope", choices=SCOPES, default="all", help="천장 적용 구간: all, two(19→20·21→22), low(15→18)")
    ap.add_argument("--event", choices=EVENTS, default="none",
                    help="썬데이: none, destroy(파괴 30%%↓), cost(비용 30%%↓), shining(둘 다)")
    ap.add_argument("--protect", action="store_true", help="15~17성 파괴 방지 (기본 시도비 200%% 추가)")
    ap.add_argument("--start", type=float, default=2.0,
                    help="천장 시작 시점: 실패가 round(start/p)회 쌓인 다음 시도부터 보정 (기본 2 = 선정안, 1 = 초기안)")
    ap.add_argument("--compare", action="store_true", help="README 결론표 재현: 시작 시점 비교 + 적용 범위 비교")
    ap.add_argument("--starts-plot", action="store_true", help="천장 시작 시점별 예산-달성률 그래프")
    ap.add_argument("--range", choices=("p10-p90", "p25-p75"), default="p10-p90", help="편차 범위 막대")
    ap.add_argument("--cumulative", action="store_true", help="누적 기대비용으로 보기")
    ap.add_argument("--grid", action="store_true", help="레벨 4종 × 시세 5·10·20억 비교")
    ap.add_argument("--budget", action="store_true", help="예산별 22성 달성률 그래프")
    ap.add_argument("--out", help="그래프 저장 경로(png). 생략하면 창으로 띄움")
    a = ap.parse_args()

    if a.price % 5:
        print("참고: 장비 시세는 5억 단위를 권장해요.")

    lo, hi = (10, 90) if a.range == "p10-p90" else (25, 75)
    res = analyze(a.level, a.price, a.scope, a.event, a.protect, a.start)
    sd0, sd1 = res.total_sd
    print(f"{a.level}제, 시세 {a.price:g}억, 구간 {a.scope}, 썬데이 {a.event}, 파괴 방지 {'켬' if a.protect else '끔'}, 천장 시작 {a.start:g}/p")
    print(f"기대 총비용 {res.total_mean:.2f}억 | 표준편차 {sd0:.2f} → {sd1:.2f}억 | 시도비 ×{res.alpha:.3f}")
    print(f"시도비 메소 소각 {res.sink[0]:.2f} → {res.sink[1]:.2f}억 ({(res.sink[1] / res.sink[0] - 1) * 100:+.1f}%)"
          f" | 복구용 장비 {res.copies[0]:.2f} → {res.copies[1]:.2f}개")
    print(f"{'단계':>8} {'현행 기대':>9} {'현행 σ':>8} {'개선 기대':>9} {'개선 σ':>8}")
    for k, s in enumerate(STAGES):
        print(f"{s:>3}→{s + 1:<3} {res.base_mean[k]:>10.2f} {np.sqrt(res.base_var[k]):>9.2f}"
              f" {res.imp_mean[k]:>10.2f} {np.sqrt(res.imp_var[k]):>9.2f}")

    if a.compare:
        compare(a)
        return
    if a.grid:
        fig = plot_grid(scope=a.scope, event=a.event, cumulative=a.cumulative, protect=a.protect)
    elif a.budget:
        fig = plot_attainment(a.level, a.price, (a.scope, "two") if a.scope == "all" else (a.scope,), a.event, protect=a.protect)
    elif a.starts_plot:
        fig = plot_starts(a.level, a.price, scope=a.scope, event=a.event, protect=a.protect)
    else:
        fig = plot_stages(a.level, a.price, a.scope, a.event, a.cumulative, lo, hi, protect=a.protect, start=a.start).figure
        fig.tight_layout()
    if a.out:
        fig.savefig(a.out, dpi=150)
        print(f"저장: {a.out}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
