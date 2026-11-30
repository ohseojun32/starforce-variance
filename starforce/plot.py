"""그래프: 단계별 기대비용(±1σ), 레벨×시세 비교, 예산별 달성률."""
from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

from .model import LEVELS, STAGES, analyze
from .simulate import attainment, simulate

CUR, IMP = "#b9bdc6", "#1f6feb"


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


def plot_stages(level=200, price=5.0, scope="all", cumulative=False, ax=None):
    """x축 스타포스 단계, y축 단계별(또는 누적) 기대비용과 ±1σ."""
    res = analyze(level, price, scope)
    bm, im = res.base_mean, res.imp_mean
    bs, isd = np.sqrt(res.base_var), np.sqrt(res.imp_var)
    if cumulative:
        bm, im = bm.cumsum(), im.cumsum()
        bs, isd = np.sqrt(res.base_var.cumsum()), np.sqrt(res.imp_var.cumsum())
    ax = ax or plt.subplots(figsize=(9, 4.8))[1]
    x, w = np.arange(len(STAGES)), 0.38
    ax.bar(x - w / 2, bm, w, yerr=[np.minimum(bs, bm), bs], capsize=4, color=CUR, label=T("현행", "current"))
    ax.bar(x + w / 2, im, w, yerr=[np.minimum(isd, im), isd], capsize=4, color=IMP, label=T("편차 개선 후", "soft pity"))
    labels = [f"{s + 1}" if cumulative else f"{s}→{s + 1}" for s in STAGES]
    ax.set_xticks(x, labels)
    ax.set_xlabel(T("도달 단계 (누적)" if cumulative else "스타포스 강화 단계",
                    "star reached (cumulative)" if cumulative else "star force step"))
    ax.set_ylabel(T("기대비용 (억 메소)", "expected cost (100M meso)"))
    sd0, sd1 = res.total_sd
    ax.set_title(T(f"{level}제 · 장비 시세 {price:g}억 · 표준편차 {sd0:.1f}→{sd1:.1f}억 · 시도비 ×{res.alpha:.3f}",
                   f"Lv{level} · item {price:g} · SD {sd0:.1f}→{sd1:.1f} · cost ×{res.alpha:.3f}"), fontsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    return ax


def plot_grid(prices=(5, 10, 20), scope="all", cumulative=False):
    """레벨 4종 × 시세 여러 개를 한 장에 비교한다."""
    fig, axes = plt.subplots(len(prices), len(LEVELS), figsize=(4.2 * len(LEVELS), 3.4 * len(prices)),
                             squeeze=False)
    for i, price in enumerate(prices):
        for j, level in enumerate(LEVELS):
            ax = plot_stages(level, price, scope, cumulative, ax=axes[i][j])
            ax.title.set_fontsize(9)
            ax.tick_params(labelsize=8)
            if i or j:
                ax.get_legend().remove()
    fig.tight_layout()
    return fig


def plot_attainment(level=200, price=5.0, scope="all", n=200_000):
    """예산별 22성 달성률: 현행 vs 천장."""
    budgets = np.arange(20, 301, 5)
    cur = attainment(simulate(level, price, None, n), budgets)
    imp = attainment(simulate(level, price, scope, n), budgets)
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(budgets, cur, color=CUR, lw=2.5, label=T("현행", "current"))
    ax.plot(budgets, imp, color=IMP, lw=2.5, label=T("편차 개선 후", "soft pity"))
    diff = imp - cur
    cross = budgets[np.argmax((diff > 0) & (budgets > budgets[np.argmin(diff)]))]
    ax.axvline(cross, ls="--", color="gray")
    ax.text(cross + 3, 5, T(f"교차 약 {cross}억", f"crossover ≈ {cross}"), color="gray")
    ax.set_xlabel(T("예산 (억 메소)", "budget (100M meso)"))
    ax.set_ylabel(T("22성 달성률 (%)", "P(reach 22★) %"))
    ax.set_title(T(f"{level}제 · 시세 {price:g}억: 예산별 달성률", f"Lv{level} · item {price:g}: attainment by budget"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    return fig
