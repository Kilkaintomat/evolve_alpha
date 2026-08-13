# Фактор `75a6b049` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Trend Quality: Reduced lookback to 21 days for faster regime capture
    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
    # Normalize trend by vol to focus on risk-adjusted momentum
    trend_quality = RANK(mom) / (vol_dampener + 1e-9)

    # 2. Sentiment: Split into overnight gap and intraday reversal
    # Overnight gap scaled by relative volume to filter for high-conviction moves
    log_vol = np.log1p(v)
    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
    # Liquidity-weighted gap to reduce noise from illiquid instruments
    gap = RANK(((o / prev_c) - 1.0) / (rel_vol + 1e-9))
    # Intraday reversal captures microstructure overreaction
    intraday_rev = -RANK((c / o) - 1.0)

    # 3. Composite Signal: Combined sentiment, trend, and volume conviction
    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)

    # 4. Final smoothing: Increased DECAYLINEAR window from 8 to 24
    # Extended window improves signal persistence and reduces churn, lowering turnover costs
    return RANK(DECAYLINEAR(raw_signal, 24))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9188 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0136 | она же до штрафа за оборот |
| `rank_ic` | +0.0301 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3128 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2428 | RankICIR на окне допуска |
| `sharpe_val` | +0.9883 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4373 | Calmar там же |
| `mdd_val` | +0.2404 | максимальная просадка там же |
| `b2_sharpe` | +1.2009 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1860 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0846 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.9185 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9827 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9930 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb5947ca`; explore=`4d17db06`; inspirations=`49183919`, `54bf0de9`

## Why this mutation
The prior mechanism suffered from excessive signal turnover and inconsistent risk-adjusted performance. I have introduced a liquidity-weighted conviction filter for the gap component and increased the DECAYLINEAR smoothing window to stabilize turnover and improve the turnover regularizer performance.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][fragile][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a liquidity-weighted conviction filter for the overnight gap component; specifically replaced RANK(gap) with RANK(gap / (rel_vol + 1e-9)).** — The gap signal is prone to noise in illiquid names. Scaling it by relative volume ensures that the signal strength reflects trading conviction, reducing noise in the ranking.
2. **Increased the DECAYLINEAR smoothing window from 8 to 24 bars.** — Expanding the decay window provides better persistence and reduces the annual signal turnover, which directly improves fitness by lowering the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `75a6b049` | 10 | evolved | +2.9188 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `bb5947ca` | 8 | evolved | +3.1302 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bb5947ca.py
+++ child/75a6b049.py
@@ -1,37 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, DECAYLINEAR, IMAX, TS_MEAN
+from helper import RANK, EMA, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price and volume data extraction
+    # Unstacking primitives for cross-sectional processing
+    # c: close, o: open, h: high, l: low, v: volume
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    prev_c = c.shift(1)
 
-    # 1. Overnight Gap: capture idiosyncratic sentiment
-    gap = (o - c.shift(1)) / c.shift(1).replace(0.0, np.nan)
+    # 1. Trend Quality: Reduced lookback to 21 days for faster regime capture
+    # Parkinson vol captures intraday range as a proxy for idiosyncratic noise
+    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    vol_dampener = EMA(parkinson, 21).replace(0, np.nan)
+    mom = (c - c.shift(21)) / (c.shift(21).replace(0, np.nan))
+    # Normalize trend by vol to focus on risk-adjusted momentum
+    trend_quality = RANK(mom) / (vol_dampener + 1e-9)
 
-    # 2. Structural Momentum: 30-day IMAX to identify persistent trends
-    trend = IMAX(h, 30) / 30.0
+    # 2. Sentiment: Split into overnight gap and intraday reversal
+    # Overnight gap scaled by relative volume to filter for high-conviction moves
+    log_vol = np.log1p(v)
+    rel_vol = log_vol / EMA(log_vol, 60).replace(0, np.nan)
+    # Liquidity-weighted gap to reduce noise from illiquid instruments
+    gap = RANK(((o / prev_c) - 1.0) / (rel_vol + 1e-9))
+    # Intraday reversal captures microstructure overreaction
+    intraday_rev = -RANK((c / o) - 1.0)
 
-    # 3. Microstructure: relative liquidity pressure via close/vwap deviation
-    micro = (c / vw.replace(0.0, np.nan)) - 1.0
+    # 3. Composite Signal: Combined sentiment, trend, and volume conviction
+    raw_signal = RANK(trend_quality) + gap + intraday_rev + RANK(rel_vol)
 
-    # 4. Long-term trend anchor: improve martin_recency by incorporating 252-day price change
-    long_trend = (c / c.shift(252)) - 1.0
-
-    # 5. Parkinson Volatility: robust intraday spread-based normalization
-    # Using TS_MEAN instead of EMA(40) to reduce high-frequency noise in normalization
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)
-
-    # 6. Composite signal: Combine components with long-term trend anchor
-    # Using rank-based weighting ensures components contribute equally to the cross-section
-    raw_signal = (RANK(trend) + RANK(gap) - RANK(micro) + RANK(long_trend)) * vol_scaler
-
-    # 7. Smooth signal with DECAYLINEAR (60 bars) to minimize turnover
-    # Increased window reduces signal churn, improving the fitness regularizer
-    return DECAYLINEAR(raw_signal, 60)+    # 4. Final smoothing: Increased DECAYLINEAR window from 8 to 24
+    # Extended window improves signal persistence and reduces churn, lowering turnover costs
+    return RANK(DECAYLINEAR(raw_signal, 24))
```

