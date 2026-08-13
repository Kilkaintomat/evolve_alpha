# Фактор `b3b984eb` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw returns
    ret = adj_c.pct_change(fill_method=None)
    
    # 1. Beta-neutralization: isolate idiosyncratic return
    # REGBETA captures stock sensitivity to market movements per 20-day window
    beta = REGBETA(ret, mkt_ret, 20)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Microstructure: Overnight gap component
    gap = (o / c.shift(1)) - 1.0
    
    # 3. Liquidity proxy: Amihud using ZSCORE for better differentiation of illiquid names
    # ZSCORE instead of RANK provides better tail-sensitivity to extreme liquidity shocks
    amihud = ZSCORE(ret.abs() / (val + 1e-6))
    
    # 4. Momentum component: blend of short-term (20-day) and long-term (252-day) residual trends
    # Long-term trend acts as an anchor for stability, reducing reliance on transient noise
    mom_short = EMA(res_ret, 20)
    mom_long = (adj_c / adj_c.shift(252)) - 1.0
    mom = mom_short + 0.5 * mom_long
    
    # 5. Volatility dampening: Parkinson range (high/low)
    # Uses intraday range as a more sensitive volatility proxy than TS_STD
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_damp = EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5
    
    # 6. Composite construction: combine momentum, gap, and liquidity with vol-scaling
    # Liquidity-conditioned momentum prevents entry into high-impact friction regimes
    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
    raw_signal = (liq_adj_mom + RANK(gap)) / (vol_damp + 1e-9)
    
    # 7. Final smoothing: Increased decay window to 60 for low-churn signal persistence
    # This balances turnover costs with recency requirements to maximize net fitness
    return DECAYLINEAR(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5179 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5334 | она же до штрафа за оборот |
| `rank_ic` | +0.0253 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7632 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1986 | RankICIR на окне допуска |
| `sharpe_val` | +1.6007 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4054 | Calmar там же |
| `mdd_val` | +0.2427 | максимальная просадка там же |
| `b2_sharpe` | +1.7216 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2883 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1021 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.1913 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9991 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`37ddcecd`; explore=`3826fa10`; inspirations=`c9c913b3`, `cd1ab316`

## Why this mutation
The signal stability is improved by increasing the DECAYLINEAR window from 5 to 60 to reduce churn and turnover costs. We add liquidity conditioning using Amihud-style ZSCORE normalization to differentiate stocks better, and introduce a 252-day trend anchor to reduce noise in the recency-weighted metrics.

## Insights used
- [turnover_optimization]
- [new_mechanism]
- [performance_bottleneck]

## Concrete changes from the parent
1. **Increased signal smoothing window from 5 to 60 bars.** — High turnover (81.7) and high autocorrelation were dragging down the net fitness score. Increasing the DECAYLINEAR window directly addresses the turnover penalty through improved signal persistence.
2. **Applied ZSCORE normalization to Amihud liquidity proxy.** — Replacing RANK with ZSCORE for the Amihud illiquidity measure allows the factor to better differentiate extreme illiquid stocks, improving overall cross-sectional robustness.
3. **Added long-term (252-day) trend anchor.** — Introducing a long-term return component stabilizes the factor against transient noise and helps mitigate the negative martin_recency observed in recent performance blocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b3b984eb` | 9 | evolved | +2.5179 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

