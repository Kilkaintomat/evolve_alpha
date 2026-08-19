# Фактор `3ae291b1` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure analysis
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Parkinson Volatility as a proxy for intraday range-based noise
    # Normalizing by this range helps filter out volatile, low-conviction price moves
    parkinson = (LOG(h / l))**2
    avg_parkinson = TS_MEAN(parkinson, 60)
    
    # Abnormal Turnover: Measure liquidity shocks relative to 60-bar baseline
    # High turnover relative to mean suggests institutional activity
    avg_v = TS_MEAN(v, 60)
    abnormal_vol = v / avg_v.replace(0, 1.0)

    # Normalized reversal mechanism: Close-to-low proximity adjusted for liquidity
    # A lower low-to-close relative to the range and volume implies an oversold condition
    # We use a 20-bar lookback for the minimum price floor
    from helper import TS_MIN
    raw_signal = (TS_MIN(l, 20) / c) * abnormal_vol / (avg_parkinson + 1e-6)
    
    # Smooth with DECAYLINEAR to suppress noise and control turnover
    # 60-bar window provides persistence and reduces churn significantly
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ZSCORE to ensure ranking stability
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5019 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8644 | она же до штрафа за оборот |
| `rank_ic` | +0.0086 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.8239 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1301 | RankICIR на окне допуска |
| `sharpe_val` | +1.1948 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6813 | Calmar там же |
| `mdd_val` | +0.3031 | максимальная просадка там же |
| `b2_sharpe` | -1.0816 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3045 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0505 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +145.0014 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9976 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7525 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`46a6932f`; explore=`a372184d`; inspirations=`51d9f814`, `24897946`

## Why this mutation
Combining volume-based liquidity filtering with a longer-term decay function to address the excessive turnover noted in lineage insights. By incorporating Parkinson range normalization, the mechanism becomes less sensitive to intraday noise and more focused on structural liquidity regimes.

## Insights used
- The current signal has excessive turnover (1726.0) causing a high turnover penalty (4.315). Replace the short-term 5-bar TS_MIN with a longer window or decay function to reduce churn and improve net PnL.
- The factor relies on raw low-to-close proximity, which is noisy at hourly intervals. Incorporate volume-based normalization or VWAP-to-close spreads to improve signal robustness and reduce sensitivity to microstructure noise.
- The factor autocorr (0.654) indicates a fast-decaying signal. Apply a time-series decay filter (e.g., DECAYLINEAR) to the raw output to stabilize the ranking and reduce execution costs.

## Concrete changes from the parent
1. **Implemented a multi-stage liquidity filter combining Parkinson vol range with abnormal volume.** — This reduces noise from raw price levels (low-to-close) by weighting the reversal signal by intraday volatility and liquidity shocks, making the mechanism more robust to microstructure noise.
2. **Replaced the short-term 5-bar window with a 60-bar DECAYLINEAR smoothing filter.** — Extending the signal persistence reduces daily ranking churn and the associated turnover penalty, directly addressing the high turnover observed in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3ae291b1` | 4 | evolved | +0.5019 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `46a6932f` | 1 | seed | -0.9734 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/46a6932f.py
+++ child/3ae291b1.py
@@ -1,12 +1,34 @@
-"""Alpha158 MIN5: lowest low over 5 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; lower channel level normalised. Data: low, close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MIN
-
+from helper import ZSCORE, DECAYLINEAR, TS_MEAN, LOG
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_MIN(lo, 5) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract prices and volume data for microstructure analysis
+    # Unstacking to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+
+    # Parkinson Volatility as a proxy for intraday range-based noise
+    # Normalizing by this range helps filter out volatile, low-conviction price moves
+    parkinson = (LOG(h / l))**2
+    avg_parkinson = TS_MEAN(parkinson, 60)
+    
+    # Abnormal Turnover: Measure liquidity shocks relative to 60-bar baseline
+    # High turnover relative to mean suggests institutional activity
+    avg_v = TS_MEAN(v, 60)
+    abnormal_vol = v / avg_v.replace(0, 1.0)
+
+    # Normalized reversal mechanism: Close-to-low proximity adjusted for liquidity
+    # A lower low-to-close relative to the range and volume implies an oversold condition
+    # We use a 20-bar lookback for the minimum price floor
+    from helper import TS_MIN
+    raw_signal = (TS_MIN(l, 20) / c) * abnormal_vol / (avg_parkinson + 1e-6)
+    
+    # Smooth with DECAYLINEAR to suppress noise and control turnover
+    # 60-bar window provides persistence and reduces churn significantly
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    
+    # Final cross-sectional ZSCORE to ensure ranking stability
+    return ZSCORE(smoothed_signal)
```

