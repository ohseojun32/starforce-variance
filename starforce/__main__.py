"""명령줄 실행: python -m starforce --level 200 --price 5"""
import argparse

import matplotlib.pyplot as plt
import numpy as np

from .model import LEVELS, SCOPES, STAGES, analyze
from .plot import plot_attainment, plot_grid, plot_stages


def main():
    ap = argparse.ArgumentParser(description="스타포스 단계별 기대비용: 현행 vs 편차 개선")
    ap.add_argument("--level", type=int, choices=LEVELS, default=200, help="장비 레벨")
    ap.add_argument("--price", type=float, default=5, help="장비 시세(억), 5억 단위 권장")
    ap.add_argument("--scope", choices=SCOPES, default="all", help="천장 적용 구간: all, two(19→20·21→22), low(15→18)")
    ap.add_argument("--cumulative", action="store_true", help="누적 기대비용으로 보기")
    ap.add_argument("--grid", action="store_true", help="레벨 4종 × 시세 5·10·20억 비교")
    ap.add_argument("--budget", action="store_true", help="예산별 22성 달성률 그래프")
    ap.add_argument("--out", help="그래프 저장 경로(png). 생략하면 창으로 띄움")
    a = ap.parse_args()

    if a.price % 5:
        print("참고: 장비 시세는 5억 단위를 권장해요.")

    res = analyze(a.level, a.price, a.scope)
    sd0, sd1 = res.total_sd
    print(f"{a.level}제, 시세 {a.price:g}억, 구간 {a.scope}")
    print(f"기대 총비용 {res.total_mean:.2f}억 | 표준편차 {sd0:.2f} → {sd1:.2f}억 | 시도비 ×{res.alpha:.3f}")
    print(f"{'단계':>8} {'현행 기대':>9} {'현행 σ':>8} {'개선 기대':>9} {'개선 σ':>8}")
    for k, s in enumerate(STAGES):
        print(f"{s:>3}→{s + 1:<3} {res.base_mean[k]:>10.2f} {np.sqrt(res.base_var[k]):>9.2f}"
              f" {res.imp_mean[k]:>10.2f} {np.sqrt(res.imp_var[k]):>9.2f}")

    if a.grid:
        fig = plot_grid(scope=a.scope, cumulative=a.cumulative)
    elif a.budget:
        fig = plot_attainment(a.level, a.price, a.scope)
    else:
        fig = plot_stages(a.level, a.price, a.scope, a.cumulative).figure
        fig.tight_layout()
    if a.out:
        fig.savefig(a.out, dpi=150)
        print(f"저장: {a.out}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
