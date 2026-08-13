# Фактор `98d0ab08` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual trend: 120d decay window for structural persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120)

    # 2. Microstructure: Fast intraday reversal (10d EMA) to capture friction
    intraday_rev = -RANK(EMA((c / o) - 1.0, 10))

    # 3. Relative Volume: Capture liquidity shocks (abnormal volume)
    rel_vol = RANK(v / TS_MEAN(v, 60).replace(0, 1e-9))

    # 4. Parkinson Volatility Filter: Robust rank-based dampening of signal in high-vol regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 - RANK(EMA(park, 60))

    # 5. Composite Construction: Balance trend, mean-reversion, and liquidity/volatility drivers
    # Weights balanced to manage turnover and signal quality
    raw_signal = (0.4 * RANK(trend) + 0.3 * intraday_rev + 0.3 * rel_vol) * vol_dampener

    # Final ranking for uniform cross-sectional distribution
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8090 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0756 | она же до штрафа за оборот |
| `rank_ic` | +0.0308 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4936 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3067 | RankICIR на окне допуска |
| `sharpe_val` | +1.3753 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9295 | Calmar там же |
| `mdd_val` | +0.2648 | максимальная просадка там же |
| `b2_sharpe` | +0.1362 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0160 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1127 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +106.6666 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8654 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9834 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d74874ac`; explore=`3fe097a8`; inspirations=`a95cbf3b`, `38f312ec`

## Why this mutation
The current factor suffers from high signal noise and poor recency-weighted consistency. By replacing the ZSCORE-based volatility dampener with a rank-based Parkinson range filter and incorporating a volume-turnover anomaly, the new mechanism addresses both the signal-to-noise ratio and the liquidity-driven price impact, while improving the consistency of performance across market regimes.

## Insights used
- turnover_regularization
- mechanism_optimization
- new_mechanism

## Concrete changes from the parent
1. **Replace ZSCORE-based volatility dampener with a rank-based Parkinson range filter.** — ZSCORE is prone to extreme outliers during volatility spikes which zeroes out the signal; a rank-based filter provides a robust, bounded normalization that preserves signal ordering during regime shifts.
2. **Incorporate a 'Relative Volume' factor: VOLUME / TS_MEAN(VOLUME, 60).** — Abnormal trading volume is a standard proxy for liquidity shocks and information diffusion; this reduces reliance on momentum and helps capture microstructure alpha distinct from current trend components.
3. **Reduce intraday reversal window from 20d to 10d.** — Shortening the window increases responsiveness to fast microstructure frictions rather than drifting with historical noise, as suggested by the high turnover of the previous 20d EMA implementation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `98d0ab08` | 34 | evolved | +2.8090 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

