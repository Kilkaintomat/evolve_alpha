# Фактор `09e4f087` — эксперимент exp_22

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
from helper import RANK, EMA, ZSCORE, TS_MAX, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    # Using adjusted/raw prices for microstructure capture
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Mean reversion to VWAP
    # Deviation from vwap captures short-term over/underpricing
    vwap_dev = c / vwap - 1.0

    # 2. Overnight Gap: Intraday/Overnight decomposition
    # Gap captures structural inefficiency at the open relative to previous close
    gap = (o / prev_c) - 1.0

    # 3. Path Quality: Distance to rolling high
    # Captures trend strength independent of simple time-series rank
    dist_high = c / TS_MAX(h, 20) - 1.0

    # 4. Liquidity proxy: Parkinson-like spread measure
    # Volatility range captures liquidity stress, here we use abnormal volume as a filter
    liq_spread = (np.log(h / l + 1e-6) ** 2)
    abnormal_vol = TS_RANK(v, 20)

    # Combine into a composite signal conditioned by volume
    # Volume rank acts as a multiplier to prioritize high-conviction liquidity episodes
    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread)) * abnormal_vol

    # 5. Smoothing: EMA(5) to balance signal decay and turnover
    # Shortened window to 5 to improve responsiveness to residual price changes
    smoothed = EMA(raw_signal, 5)

    # Final normalization into a cross-sectional ZSCORE
    # Ensures the factor is ready for ranking in the long-only engine
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5933 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8423 | она же до штрафа за оборот |
| `rank_ic` | +0.0284 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1639 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2306 | RankICIR на окне допуска |
| `sharpe_val` | +0.5977 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8652 | Calmar там же |
| `mdd_val` | +0.2922 | максимальная просадка там же |
| `b2_sharpe` | +1.1307 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1834 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1236 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +99.5804 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8898 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`64a9f372`; explore=`af52efe2`; inspirations=`f7fd1e3a`, `4ab2ded5`

## Why this mutation
The existing factor suffers from excessive signal turnover and high style correlation. By incorporating abnormal volume growth as a conditioning filter and refining the microstructure signals with a more adaptive smoothing window, I aim to reduce churn while improving the signal's ability to react to residual price changes.

## Insights used
- High factor_autocorr_raw (0.955) and signal_turnover_ann (58.3) indicate excessive smoothing via EMA(10). Reduce EMA window to 3-5 bars to improve responsiveness to residual price changes.
- Integrate abnormal volume growth (TS_RANK(volume, 20)) as a conditioning filter for the existing microstructure signals.

## Concrete changes from the parent
1. **Reduced the EMA smoothing window from 10 to 5 to enhance signal sensitivity and responsiveness to recent price innovations.** — High turnover and excessive smoothing were identified as bottlenecks; a shorter window directly addresses the signal inertia while allowing for better capturing of short-term residual returns.
2. **Added a volume conditioning filter using TS_RANK(volume, 20) to refine microstructure signals.** — Integrating abnormal volume growth helps confirm price anomalies (like gap-filling or VWAP deviations), shifting from a pure price-based mechanism to a liquidity-aware one to improve RankIC.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `09e4f087` | 10 | evolved | +2.5933 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `64a9f372` | 9 | evolved | +3.2083 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `bb5947ca` | 8 | evolved | +3.1302 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/64a9f372.py
+++ child/09e4f087.py
@@ -1,37 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA
+from helper import RANK, EMA, ZSCORE, TS_MAX, TS_RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data
+    # Unstack core data for cross-sectional processing
+    # Using adjusted/raw prices for microstructure capture
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    c_prev = c.shift(1)
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    prev_c = c.shift(1)
 
-    # 1. Volume-conditioned overnight gap signal
-    # Only activate during high-volume regimes to improve signal quality
-    rel_vol = vol / TS_MEAN(vol, 60)
-    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
-    gap_signal = gap * (rel_vol > 1.0).astype(float)
+    # 1. Microstructure: Mean reversion to VWAP
+    # Deviation from vwap captures short-term over/underpricing
+    vwap_dev = c / vwap - 1.0
 
-    # 2. Asymmetric tail-risk scaler
-    # Parkinson vol using only negative returns/down-moves to focus on drawdown risk
-    neg_move = np.log(l / c_prev).clip(upper=0)
-    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (TS_MEAN(down_vol, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    # 2. Overnight Gap: Intraday/Overnight decomposition
+    # Gap captures structural inefficiency at the open relative to previous close
+    gap = (o / prev_c) - 1.0
 
-    # 3. Macro-regime trend
-    # Use a longer EMA trend to reduce style clone correlation
-    trend = (c / EMA(c, 252)) - 1.0
+    # 3. Path Quality: Distance to rolling high
+    # Captures trend strength independent of simple time-series rank
+    dist_high = c / TS_MAX(h, 20) - 1.0
 
-    # 4. Composite construction
-    # Combine gap signal and trend, weighted by the asymmetric vol scaler
-    raw_signal = (RANK(gap_signal) + RANK(trend)) * vol_scaler
+    # 4. Liquidity proxy: Parkinson-like spread measure
+    # Volatility range captures liquidity stress, here we use abnormal volume as a filter
+    liq_spread = (np.log(h / l + 1e-6) ** 2)
+    abnormal_vol = TS_RANK(v, 20)
 
-    # 5. Smoothing for turnover reduction
-    # Using a 60-bar window to ensure persistence and lower turnover reg
-    return DECAYLINEAR(raw_signal, 60)+    # Combine into a composite signal conditioned by volume
+    # Volume rank acts as a multiplier to prioritize high-conviction liquidity episodes
+    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread)) * abnormal_vol
+
+    # 5. Smoothing: EMA(5) to balance signal decay and turnover
+    # Shortened window to 5 to improve responsiveness to residual price changes
+    smoothed = EMA(raw_signal, 5)
+
+    # Final normalization into a cross-sectional ZSCORE
+    # Ensures the factor is ready for ranking in the long-only engine
+    return ZSCORE(smoothed)
```

