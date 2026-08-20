# Фактор `227e3649` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for transformation
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Beta-neutralization: Remove market sensitivity (REGBETA is robust for cross-sectional consistency)
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Order-flow imbalance captures buying/selling pressure within the daily range
    # Helps differentiate price trend from simple noise
    imbalance = ((c - l) - (h - c)) / (h - l + 1e-9)

    # 3. Volatility dampening: Parkinson volatility range proxy
    # Better at capturing intraday risk than standard deviation of returns
    parkinson = (np.log(h / l) ** 2)
    
    # 4. Momentum component: 40-day momentum, neutral to the market
    mom = EMA(resid_ret, 40)

    # 5. Composite signal construction
    # Combine momentum, order-flow sentiment, and penalize volatility using RANK for stability
    # RANK ensures cross-sectional uniformity across the 50-stock universe
    raw_signal = RANK(mom) + RANK(imbalance) - RANK(parkinson)

    # 6. Final smoothing: 10-day decay to improve responsiveness to short-term alpha signals
    # Balances the turnover regularizer penalty with signal accuracy
    final_factor = DECAYLINEAR(raw_signal, 10)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8523 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9805 | она же до штрафа за оборот |
| `rank_ic` | +0.0298 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +8.2526 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0014 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3895 | RankICIR на окне допуска |
| `sharpe_val` | +1.9766 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3734 | Calmar там же |
| `mdd_val` | +0.2969 | максимальная просадка там же |
| `b2_sharpe` | +2.7498 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5732 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1386 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +51.2725 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9734 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9983 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`704d4035`; explore=`a01281c7`; inspirations=`e2df3fed`, `371e8cfc`

## Why this mutation
I am combining the robust momentum structure of the high-fitness parent with the liquidity and microstructure insights from the under-utilized parent. By introducing an order-flow imbalance component and replacing standard deviation with a Parkinson range volatility-dampening mechanism, I aim to improve both the signal's information horizon and its resistance to market noise.

## Insights used
- volatility_scaling (beneficial, medium)
- mechanism_expansion (neutral, medium)
- signal_neutralization (beneficial, high)

## Concrete changes from the parent
1. **Replaced TS_STD(ret, 20) with Parkinson range (high/low) normalization for volatility dampening.** — Parkinson range better captures intraday volatility spikes, helping the signal remain risk-consistent during turbulent periods, improving the information horizon.
2. **Introduced an order-flow imbalance alpha component: (close - low) - (high - close) / (high - low).** — This captures micro-structural sentiment and buying pressure relative to the daily range, providing a distinct, non-correlated source of alpha compared to simple price momentum.
3. **Added pre-ranking beta-neutralization using REGBETA.** — Explicitly neutralizing market beta ensures the factor captures pure idiosyncratic alpha, reducing reliance on overall market direction and improving the long-short book consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `227e3649` | 8 | evolved | +2.8523 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

