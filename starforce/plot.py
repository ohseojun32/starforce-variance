"""그래프: 단계별 비용 편차 범위와 중앙값, 레벨×시세 비교, 예산별 달성률."""
from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

from .model import LEVELS, STAGES, analyze
from .simulate import attainment, simulate, simulate_stages, spread

CUR, IMP = "#aeb3bd", "#1f6feb"
EVENT_LABEL = {"none": "썬데이 없음", "destroy": "파괴 30%↓", "cost": "비용 30%↓", "shining": "샤이닝"}


def use_korean_font() -> bool:
    """설치된 한글 글꼴이 있으면 사용한다. 없으면 영문 라벨로 그린다."""
    names = {f.name for f in font_manager.fontManager.ttflist}
    for cand in ("Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans KR"):
        if cand in names:
            matplotlib.rcParams["font.family"] = cand
            matplotlib.rcParams["axes.unicode_minus"] = False
            return True
    return False


KO = use_korean_font()
T = (lambda ko, en: ko) if KO else (lambda ko, en: en)


def plot_stages(level=200, price=5.0, scope="all", event="none", cumulative=False,
                lo=10, hi=90, n=100_000, ax=None, protect=False, start=1.0):
    """x축 스타포스 단계, y축 비용. 막대 = 편차 범위(P{lo}~P{hi}), 점 = 중앙값, 가로선 = 평균."""
    res = analyze(level, price, scope, event, protect, start)
    cur = simulate_stages(level, price, None, event, protect, n=n, seed=11)
    imp = simulate_stages(level, price, scope, event, protect, n=n, seed=22, start=start)
    m0, m1 = res.base_mean, res.imp_mean
    if cumulative:
        cur, imp = cur.cumsum(axis=0), imp.cumsum(axis=0)
        m0, m1 = m0.cumsum(), m1.cumsum()
    sc, si = spread(cur, lo, hi), spread(imp, lo, hi)

    ax = ax or plt.subplots(figsize=(9, 4.8))[1]
    x, off, w = np.arange(len(STAGES)), 0.16, 0.14
    for s, mu, dx, col, lab in ((sc, m0, -off, CUR, T("현행", "current")), (si, m1, off, IMP, T("편차 개선 후", "soft pity"))):
        ax.bar(x + dx, s[:, 2] - s[:, 0], w, bottom=s[:, 0], color=col, label=lab, zorder=2)
        ax.hlines(mu, x + dx - w * 0.9, x + dx + w * 0.9, color="#14161c", linewidth=2.2, zorder=3)
        ax.scatter(x + dx, s[:, 1], s=46, facecolor="white", edgecolor="#14161c", linewidth=1.8, zorder=4)
    ax.scatter([], [], s=46, facecolor="white", edgecolor="#14161c", linewidth=1.8, label=T("중앙값", "median"))
    ax.plot([], [], color="#14161c", linewidth=2.2, label=T("평균", "mean"))

    labels = [f"{s + 1}" if cumulative else f"{s}→{s + 1}" for s in STAGES]
    ax.set_xticks(x, labels)
    ax.set_xlabel(T("도달 단계 (누적)" if cumulative else "스타포스 강화 단계",
                    "star reached (cumulative)" if cumulative else "star force step"))
    ax.set_ylabel(T(f"비용 (억 메소), 막대 = P{lo}~P{hi}", f"cost (100M meso), bar = P{lo}-P{hi}"))
    tot_c = spread(cur.sum(axis=0) if not cumulative else cur[-1], lo, hi)
    tot_i = spread(imp.sum(axis=0) if not cumulative else imp[-1], lo, hi)
    wc, wi = tot_c[2] - tot_c[0], tot_i[2] - tot_i[0]
    ax.set_title(T(f"{level}제 · 시세 {price:g}억 · {EVENT_LABEL[event]} · 총비용 P{lo}~P{hi} 폭 {wc:.0f}→{wi:.0f}억 · 시도비 ×{res.alpha:.3f}",
                   f"Lv{level} · item {price:g} · {event} · total P{lo}-P{hi} width {wc:.0f}→{wi:.0f} · cost ×{res.alpha:.3f}"),
                 fontsize=10)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color="#e3e5ea", zorder=0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    return ax


def plot_grid(prices=(5, 10, 20), scope="all", event="none", cumulative=False, protect=False):
    """레벨 4종 × 시세 여러 개를 한 장에 비교한다."""
    fig, axes = plt.subplots(len(prices), len(LEVELS), figsize=(4.4 * len(LEVELS), 3.5 * len(prices)),
                             squeeze=False)
    for i, price in enumerate(prices):
        for j, level in enumerate(LEVELS):
            ax = plot_stages(level, price, scope, event, cumulative, n=40_000, ax=axes[i][j], protect=protect)
            ax.set_title(f"{level}{T('제', '')} · {price:g}{T('억', '')} · ×{analyze(level, price, scope, event, protect).alpha:.2f}",
                         fontsize=10)
            ax.set_xlabel("")
            ax.set_ylabel("")
            ax.tick_params(labelsize=7)
            if i or j:
                ax.get_legend().remove()
    fig.tight_layout()
    return fig


def plot_starts(level=200, price=5.0, starts=(1.0, 1.5, 2.0), scope="all", event="none",
                n=300_000, protect=False, mark=80):
    """천장 시작 시점별 예산-22성 달성률 곡선. mark 예산에 세로선."""
    budgets = np.arange(20, 301, 5)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    cur = attainment(simulate(level, price, None, event, protect, n=n, seed=11), budgets)
    ax.plot(budgets, cur, color=CUR, lw=2.5, label=T("현행", "current"))
    shades = {1.0: "#9ec2ff", 1.5: "#5b9bff", 2.0: IMP, 2.5: "#0b3d91"}
    for st in starts:
        a = attainment(simulate(level, price, scope, event, protect, n=n, seed=22, start=st), budgets)
        ax.plot(budgets, a, color=shades.get(st, IMP), lw=3 if st == 2.0 else 1.8,
                ls="-" if st == 2.0 else "--", label=T(f"천장 시작 {st:g}/p", f"start {st:g}/p"))
    ax.axvline(mark, ls=":", color="gray")
    ax.text(mark + 3, 95, T(f"기준 예산 {mark}억", f"reference budget {mark}"), color="gray")
    ax.set_xlabel(T("예산 (억 메소)", "budget (100M meso)"))
    ax.set_ylabel(T("22성 달성률 (%)", "P(reach 22★) %"))
    ax.set_title(T(f"{level}제 · 시세 {price:g}억: 천장 시작 시점별 예산-달성률", f"Lv{level} · item {price:g}: attainment by pity start"))
    ax.grid(color="#e3e5ea")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    return fig


def plot_attainment(level=200, price=5.0, scopes=("all", "two"), event="none", n=200_000, protect=False):
    """예산별 22성 달성률: 현행 vs 천장안(들). 첫 번째 천장안과 현행의 교차 예산을 표시."""
    if isinstance(scopes, str):
        scopes = (scopes,)
    budgets = np.arange(20, 301, 5)
    cur = attainment(simulate(level, price, None, event, protect, n=n), budgets)
    names = {"all": T("전 구간 천장", "soft pity (all)"), "two": T("두 구간 천장", "soft pity (19-20, 21-22)"),
             "low": T("15→18성 천장", "soft pity (15-18)")}
    colors = {"all": IMP, "two": "#7fb0ff", "low": "#9b8cff"}
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(budgets, cur, color=CUR, lw=2.5, label=T("현행", "current"))
    first = None
    for sc in scopes:
        imp = attainment(simulate(level, price, sc, event, protect, n=n), budgets)
        ax.plot(budgets, imp, color=colors.get(sc, IMP), lw=2.5, ls="-" if first is None else "--", label=names.get(sc, sc))
        if first is None:
            first = imp
    diff = first - cur
    cross = budgets[np.argmax((diff > 0) & (budgets > budgets[np.argmin(diff)]))]
    ax.axvline(cross, ls=":", color="gray")
    ax.text(cross + 3, 5, T(f"교차 약 {cross}억", f"crossover ≈ {cross}"), color="gray")
    ax.set_xlabel(T("예산 (억 메소)", "budget (100M meso)"))
    ax.set_ylabel(T("22성 달성률 (%)", "P(reach 22★) %"))
    ax.set_title(T(f"{level}제 · 시세 {price:g}억 · {EVENT_LABEL[event]}: 예산별 22성 달성률",
                   f"Lv{level} · item {price:g} · {event}: attainment by budget"))
    ax.grid(color="#e3e5ea")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    return fig
