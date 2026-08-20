# Фактор `0881500b` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: Unstack for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate returns and beta-neutralized residual returns
    ret = adj_c.pct_change(fill_method=None)
    beta = REGBETA(ret, mkt_ret, 60) # Longer beta window for stability
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 1. Short-term residual momentum (10-day EMA)
    mom_short = EMA(res_ret, 10)
    
    # 2. Long-term trend (252-day return) to anchor factor stability
    mom_long = (adj_c / adj_c.shift(252)) - 1.0
    
    # 3. Volume-Price Trend (VPT) proxy as volume-weighted momentum
    # Captures institutional conviction via high-volume price advances
    vpt = (v * (adj_c.pct_change()))
    vpt_signal = EMA(vpt, 20)
    
    # 4. Overnight Gap component to capture idiosyncratic sentiment
    gap = (o / c.shift(1)) - 1.0
    
    # 5. Volatility dampening using Parkinson range (High/Low)
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_damp = EMA(parkinson, 40).replace(0.0, np.nan) ** 0.5
    
    # 6. Composite construction: combine momentum, trend, and volume signals
    # RANK ensures cross-sectional robustness; vol_damp normalization keeps tails sane
    raw_signal = (RANK(mom_short) + RANK(mom_long) + RANK(vpt_signal) + RANK(gap)) / (vol_damp + 1e-9)
    
    # 7. Final smoothing: 60-day DECAYLINEAR to minimize churn and optimize turnover_reg
    # This addresses the high signal_turnover_ann penalty
    return DECAYLINEAR(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1715 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1968 | она же до штрафа за оборот |
| `rank_ic` | +0.0320 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.4232 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0042 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.4073 | RankICIR на окне допуска |
| `sharpe_val` | +2.1696 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8330 | Calmar там же |
| `mdd_val` | +0.2248 | максимальная просадка там же |
| `b2_sharpe` | +2.3630 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4614 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1351 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.1182 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9983 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9402 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`37ddcecd`; explore=`3826fa10`; inspirations=`c9c913b3`, `427ad1e7`

## Why this mutation
Combining aggressive turnover reduction to fix the high signal churn with a multi-scale momentum and volume-based mechanism to improve signal quality. This approach addresses the negative martin_recency observed in recent progeny while preserving the beta-residual skill identification.

## Insights used
- [turnover_optimization]
- [strategy_mutation]
- [performance_bottleneck]

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 5 to 60 bars.** — High factor turnover (81.7) significantly penalizes fitness; lengthening the decay window stabilizes the ranking, improves autocorrelation, and reduces the turnover regularizer.
2. **Added a long-term (252-day) momentum component to the composite factor.** — Anchoring the short-term residual momentum with a long-term trend component provides stability, which helps mitigate the poor recency-adjusted performance (negative martin_recency).
3. **Integrated a volume-price trend (VPT) proxy using volume-weighted price changes.** — Diversifies the factor away from pure price-based momentum, reducing style_max_corr and capturing institutional flow conviction that standard momentum misses.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0881500b` | 9 | evolved | +3.1715 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

