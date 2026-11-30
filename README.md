# starforce-variance

메이플스토리 스타포스 15→22성 강화 비용의 **편차**를 분석하고, 기대 총비용은 그대로 둔 채 꼬리 위험을 줄이는 **소프트 천장(soft pity)** 개선안을 비교하는 도구입니다.

- 흡수 마르코프 체인으로 단계별 기대비용과 분산을 **해석적으로** 계산합니다.
- 몬테카를로 시뮬레이션으로 P99, CVaR95, 예산별 22성 달성률을 구합니다.
- 장비 레벨(150·180·200·250제), 장비 시세(5억 단위), 썬데이 메이플 이벤트를 바꿔 가며 그래프를 그립니다.
- 그래프의 막대는 단계별 비용의 **편차 범위(P10~P90)**, 점은 **중앙값**, 가로선은 **평균**입니다. 막대가 짧을수록 운에 덜 좌우됩니다.
- 브라우저용 계산기(`docs/index.html`)는 GitHub Pages로 바로 공개할 수 있습니다.

![단계별 기대비용](assets/stages_200_5.png)

## 핵심 결과 (200제, 장비 시세 5억, 기준 시나리오)

| 지표 | 현행 | 전 구간 소프트 천장 |
| --- | ---: | ---: |
| 기대 총비용 | 117.98억 | 117.98억 (보정) |
| 표준편차 | 57.20억 | 38.14억 (−33%) |
| 시도비 배율 | ×1.000 | ×1.393 |

- 19→20성과 21→22성 두 단계가 총분산의 **79%**를 만듭니다.
- 편차를 줄이면 모두에게 이득이 아닙니다. 예산이 약 **140억 미만**이면 천장이 22성 달성률을 오히려 낮춥니다.

![예산별 달성률](assets/attainment_200_5.png)

## 메소 소각 영향

천장을 넣으면 같은 기대 총비용 안에서 파괴(장비 소모)가 줄고, 그만큼 시도비로 내는 메소가 늘어납니다.

| 200제·시세 5억·전 구간 | 현행 | 소프트 천장 |
| --- | ---: | ---: |
| 시도비 메소 소각 (완료 경로당) | 92.4억 | 99.4억 (+7.6%) |
| 복구용 장비 소모 | 5.12개 | 3.71개 (−28%) |

게임 전체 메소 소각에서 스타포스가 차지하는 비중은 공개되지 않았습니다. 넥슨은 [2024년 10월 공지](https://maplestory.nexon.com/News/Notice/All/145383)에서 메소 **생산처** 비율만 공개했습니다. 그래서 비중 s를 가정값으로 두고, 완료 경로 수가 변하지 않는다는 가정에서 전체 소각 변화율을 s × 7.6%로 추정합니다.

| 스타포스 소각 비중 s (가정) | 20% | 40% | 60% |
| --- | ---: | ---: | ---: |
| 전체 메소 소각 변화 | +1.5% | +3.0% | +4.6% |

```python
from starforce import total_sink_sensitivity
print(total_sink_sensitivity((0.2, 0.4, 0.6)))
```

실측하려면 넥슨 Open API의 스타포스 강화 기록(사용자 API 키 기반, 표본)을 모아 시도당 비용과 이벤트 전후 소모량을 비교하는 방법이 있습니다.

## 설치와 실행

```bash
git clone https://github.com/<ohseojun32>/starforce-variance.git
cd starforce-variance
pip install -r requirements.txt

python -m starforce --level 200 --price 5               # 단계별 표 + 그래프
python -m starforce --level 150 --price 20 --cumulative # 누적 보기
python -m starforce --scope two                         # 19→20, 21→22성에만 천장
python -m starforce --event shining                     # 썬데이: 파괴 30%↓ + 비용 30%↓
python -m starforce --range p25-p75                     # 편차 범위를 P25~P75로
python -m starforce --protect                           # 15~17성 파괴 방지
python -m starforce --grid --out assets/grid.png        # 레벨 4종 × 시세 5·10·20억
python -m starforce --budget                            # 예산별 22성 달성률
pytest                                                  # 테스트
```

| 옵션 | 값 | 설명 |
| --- | --- | --- |
| `--level` | 150, 180, 200, 250 | 장비 레벨 |
| `--price` | 숫자 (억) | 직전 성수 복구에 쓰는 동일 장비 시세, 5억 단위 권장 |
| `--scope` | `all`, `two`, `low` | 천장 적용 구간 (전 구간 / 19→20·21→22 / 15→18) |
| `--event` | `none`, `destroy`, `cost`, `shining` | 썬데이 메이플 (파괴 30%↓ / 비용 30%↓ / 둘 다) |
| `--range` | `p10-p90`, `p25-p75` | 편차 범위 막대 |
| `--protect` | | 15→16·16→17·17→18성 파괴 방지 (기본 시도비 200% 추가, 할인·보정 미적용) |
| `--cumulative` | | 누적 비용으로 보기 |
| `--out` | 파일 경로 | 그래프를 PNG로 저장 |

Python에서 직접 쓸 수도 있습니다.

```python
from starforce import analyze, simulate, summarize

res = analyze(level=200, price=5, scope="all")
print(res.total_mean, res.total_sd, res.alpha)
print(summarize(simulate(200, 5, "all", event="shining")))
```

## 웹 계산기

`docs/index.html` 한 파일로 동작합니다. 저장소 **Settings → Pages**에서 브랜치 `main`, 폴더 `/docs`를 고르면 `https://<your-id>.github.io/starforce-variance/`에서 열립니다.

## 모델

단계 k에서 시도 횟수 G<sub>k</sub>는 기하분포, 파괴 횟수는 B<sub>k</sub> | G<sub>k</sub> ~ Bin(G<sub>k</sub>−1, q<sub>k</sub>)이고 q<sub>k</sub> = d<sub>k</sub>/(1−p<sub>k</sub>)입니다. 실패해도 단계는 유지되고, 파괴되면 직전 성수로 복구하므로 단계들은 독립입니다.

```
C = Σ_k (c_k·G_k + r_k·B_k)
E[C_k]   = c_k·E[G] + r_k·q_k·(E[G]−1)
Var[C_k] = c_k²·Var[G] + r_k²·Var[B] + 2·c_k·r_k·q_k·Var[G]
```

**소프트 천장**: 실패(파괴 포함)가 round(1/p)회 쌓인 다음 시도부터 실패할 때마다 성공률이 p씩 오릅니다. 성공하면 카운터는 0, 직전 성수 복구 뒤에도 카운터는 유지됩니다. 천장 구간의 시도비에 배율 α를 곱해 기대 총비용을 현행과 같게 맞춥니다(α는 정확한 기대값 계산으로 구함).

## 입력값과 가정

| 항목 | 값 | 출처 |
| --- | --- | --- |
| 성공·파괴 확률 | 15·16·20성 31.5%, 나머지 15.75%, 파괴 2.055~12.6375% | 클라이언트 표시 확률 정리 ([겜스닥, 2026-11-20](https://gamesdaq.com/info/g/메이플스토리/guides/maple-starforce-cost)) |
| 시도비 | 1000 + L³(S+1)^2.7 / D, D 기본 200 (17성 150, 18성 70, 19성 45, 21성 125) | 추정 산식. 200제 17·18·19성 강화 창 금액과 일치 (테스트로 확인) |
| 복구 장비 수 | 18성 이하 1, 19~20성 2, 21성 3 | [2026년 3월 19일 업데이트](https://maplestory.nexon.com/News/Update/799) |

- 썬데이는 파괴 30% 감소(21성 이하, 줄어든 만큼 유지 확률 증가)와 시도비 30% 할인만 반영합니다. 개선안의 시도비 배율은 같은 이벤트 조건의 현행 기대 총비용에 맞춥니다.
- 복구 메소, 파괴 방지, MVP·PC방 할인은 넣지 않았습니다. 금액은 현행 실비가 아니라 **복구 메소 제외 기준 시나리오**입니다.
- 파괴되면 항상 직전 성수로 복구한다고 가정합니다(12성 복구, 중도 포기는 제외).
- 확률·비용은 패치로 바뀔 수 있습니다. `starforce/model.py` 맨 위 상수만 고치면 다시 계산됩니다.

## 구조

```
starforce/
  model.py      해석해: 단계별 평균·분산, 소프트 천장, 시도비 배율 α
  simulate.py   몬테카를로: 총비용 분포, P99·CVaR, 예산별 달성률
  economy.py    메소 소각 변화율과 전체 소각 민감도
  plot.py       그래프 (한글 글꼴이 있으면 한글, 없으면 영문 라벨)
  __main__.py   명령줄 실행
tests/          pytest (평균 보존, 표준편차 감소, 해석해-시뮬레이션 일치)
docs/index.html 브라우저 계산기 (GitHub Pages)
assets/         README 그림
```

## 참고문헌

- Kemeny & Snell, *Finite Markov Chains* (1960)
- Rothschild & Stiglitz, "Increasing Risk I" (1970) · "Equilibrium in Competitive Insurance Markets" (1976)
- Dubins & Savage, *How to Gamble If You Must* (1965)
- Rockafellar & Uryasev, "Optimization of Conditional Value-at-Risk" (2000)
- Lehdonvirta & Castronova, *Virtual Economies* (2014)

이 프로젝트는 개인 분석용이며 넥슨과 관련이 없습니다. 메이플스토리는 넥슨의 상표입니다.
