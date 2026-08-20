# Фактор `6736f803` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 37
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Relative USDRUB change, 126d window
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Adaptive Multi-scale Residual Trend: Blend 15d and 20d momentum with 20d rolling beta
    beta = REGBETA(ret, mkt_ret, 20).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Gap Factor: Overnight vs Intraday performance
    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)

    # 4. Microstructure: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Composite signal with regime tilt and gap integration
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.3 * gap - 0.4 * liq_shock, 1.0)

    # 6. Parkinson Range Volatility Scaling for improved tail-risk management
    parkinson_vol = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_scaler = EMA(parkinson_vol, 20) + 1e-9
    final_signal = raw_signal / vol_scaler

    # 7. Final rank with adaptive 5d DECAYLINEAR smoothing for high-frequency alpha
    return RANK(DECAYLINEAR(final_signal, 5))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7521 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9609 | она же до штрафа за оборот |
| `rank_ic` | +0.0196 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5613 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2232 | RankICIR на окне допуска |
| `sharpe_val` | +1.6554 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0921 | Calmar там же |
| `mdd_val` | +0.3298 | максимальная просадка там же |
| `b2_sharpe` | +1.9479 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2458 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0127 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +83.5181 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8876 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9745 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`77c3943f`; explore=`2af1e80a`; inspirations=`1b718871`, `93ede137`

## Why this mutation
I am refining the multi-scale residual momentum mechanism by replacing the static 63-day beta window with a more adaptive 20-day window to better capture regime shifts. I am also reducing the final signal smoothing to increase responsiveness and improving the volatility scaling mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.963) and signal_turnover_ann (46.3) indicate excessive smoothing.
- [strategy_mutation][beneficial][high]: Negative martin_recency (-1.052) suggests poor tail-risk management in recent performance.
- [strategy_mutation][beneficial][medium]: Apply a time-varying beta estimate (e.g., 20d window) to better capture intraday/short-term market residual performance.

## Concrete changes from the parent
1. **Reduced beta estimation window from 63 to 20 days and replaced the final EMA smoothing with a shorter 5-day DECAYLINEAR to improve responsiveness.** — High autocorrelation and lagging signals suggest the previous 63-day beta and 15-day EMA were too slow to capture rapid residual performance shifts; shorter lookbacks allow for faster adaptation to regime changes.
2. **Replaced simple return-based volatility scaling with Parkinson-range (High-Low) normalization.** — Parkinson Range captures intraday volatility more robustly than daily returns, which helps stabilize signal variance and improves tail-risk management, as reflected in the poor martin_recency metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6736f803` | 37 | evolved | +1.7521 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

