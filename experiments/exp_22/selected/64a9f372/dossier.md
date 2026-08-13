# Фактор `64a9f372` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Volume-conditioned overnight gap signal
    # Only activate during high-volume regimes to improve signal quality
    rel_vol = vol / TS_MEAN(vol, 60)
    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
    gap_signal = gap * (rel_vol > 1.0).astype(float)

    # 2. Asymmetric tail-risk scaler
    # Parkinson vol using only negative returns/down-moves to focus on drawdown risk
    neg_move = np.log(l / c_prev).clip(upper=0)
    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (TS_MEAN(down_vol, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 3. Macro-regime trend
    # Use a longer EMA trend to reduce style clone correlation
    trend = (c / EMA(c, 252)) - 1.0

    # 4. Composite construction
    # Combine gap signal and trend, weighted by the asymmetric vol scaler
    raw_signal = (RANK(gap_signal) + RANK(trend)) * vol_scaler

    # 5. Smoothing for turnover reduction
    # Using a 60-bar window to ensure persistence and lower turnover reg
    return DECAYLINEAR(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.2083 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2311 | она же до штрафа за оборот |
| `rank_ic` | +0.0323 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3613 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3716 | RankICIR на окне допуска |
| `sharpe_val` | +1.1686 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6767 | Calmar там же |
| `mdd_val` | +0.2302 | максимальная просадка там же |
| `b2_sharpe` | +2.0884 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3888 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1295 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.1280 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9984 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9873 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`bb5947ca`; explore=`148727d0`; inspirations=`49183919`, `54bf0de9`

## Why this mutation
I am introducing a regime-dependent signal that combines a long-term momentum trend with an overnight gap-liquidity filter. This mechanism mitigates the high style correlation of previous iterations while leveraging the beneficial overnight gap signal only under high-volume conviction.

## Insights used
- [style_diversification][harmful][high]
- [signal_mechanics][beneficial][medium]
- [signal_components][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a volume-conditioned overnight gap signal.** — By filtering the overnight gap component with relative volume, I reduce noise and capture information diffusion only when market conviction is high, improving RankIC robustness.
2. **Introduced an asymmetric volatility scaler using down-moves only.** — Replacing symmetric Parkinson volatility with asymmetric down-move volatility better captures tail risk, aligning with the beneficial insight regarding improved tail-risk ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `64a9f372` | 9 | evolved | +3.2083 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `bb5947ca` | 8 | evolved | +3.1302 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/bb5947ca.py
+++ child/64a9f372.py
@@ -1,37 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, DECAYLINEAR, IMAX, TS_MEAN
+from helper import RANK, DECAYLINEAR, TS_MEAN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price and volume data extraction
+    # Unstack core data
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    c_prev = c.shift(1)
 
-    # 1. Overnight Gap: capture idiosyncratic sentiment
-    gap = (o - c.shift(1)) / c.shift(1).replace(0.0, np.nan)
+    # 1. Volume-conditioned overnight gap signal
+    # Only activate during high-volume regimes to improve signal quality
+    rel_vol = vol / TS_MEAN(vol, 60)
+    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
+    gap_signal = gap * (rel_vol > 1.0).astype(float)
 
-    # 2. Structural Momentum: 30-day IMAX to identify persistent trends
-    trend = IMAX(h, 30) / 30.0
+    # 2. Asymmetric tail-risk scaler
+    # Parkinson vol using only negative returns/down-moves to focus on drawdown risk
+    neg_move = np.log(l / c_prev).clip(upper=0)
+    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
+    vol_scaler = 1.0 / (TS_MEAN(down_vol, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)
 
-    # 3. Microstructure: relative liquidity pressure via close/vwap deviation
-    micro = (c / vw.replace(0.0, np.nan)) - 1.0
+    # 3. Macro-regime trend
+    # Use a longer EMA trend to reduce style clone correlation
+    trend = (c / EMA(c, 252)) - 1.0
 
-    # 4. Long-term trend anchor: improve martin_recency by incorporating 252-day price change
-    long_trend = (c / c.shift(252)) - 1.0
+    # 4. Composite construction
+    # Combine gap signal and trend, weighted by the asymmetric vol scaler
+    raw_signal = (RANK(gap_signal) + RANK(trend)) * vol_scaler
 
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
+    # 5. Smoothing for turnover reduction
+    # Using a 60-bar window to ensure persistence and lower turnover reg
     return DECAYLINEAR(raw_signal, 60)
```

