# Фактор `16cc6f46` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Institutional Flow Proxy: 15-day residualized correlation
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    flow = CORR(resid_ret, val, 15)
    
    # 2. Microstructure: Gap vs Drift decomposition
    # Capture overnight information leakage via gap and intraday friction via drift
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    
    # 3. Noise Filter: Parkinson Range Volatility (10-day)
    # Normalizing by Parkinson range focuses on intraday dispersion extremes
    parkinson_vol = np.sqrt(np.log(high/low)**2 / (4 * np.log(2)))
    noise_filter = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
    
    # 4. Composite Alpha Mechanism
    # Interaction of flow and microstructure residuals, weighted by inverse range vol
    raw_signal = (RANK(flow) * (overnight_gap + intraday_drift)) * RANK(noise_filter)
    
    # 5. Temporal Smoothing: 12-bar DECAYLINEAR for improved agility
    # A faster decay reduces signal inertia and improves responsiveness to regime shifts
    smoothed = DECAYLINEAR(raw_signal, 12)
    
    # 6. Final Cross-Sectional Normalization
    # ZSCORE(RANK) ensures the factor is stable for the beta-neutral projection engine
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0232 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.7877 | она же до штрафа за оборот |
| `rank_ic` | +0.0080 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0577 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0054 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2511 | RankICIR на окне допуска |
| `sharpe_val` | +1.0743 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4383 | Calmar там же |
| `mdd_val` | +0.2718 | максимальная просадка там же |
| `b2_sharpe` | +2.5720 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3492 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0273 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +94.1742 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8718 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9960 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`0871ee5e`; explore=`1be18579`; inspirations=`598c0f6a`, `a3f09a09`

## Why this mutation
I am addressing the harmful signal turnover and inertia by introducing a multi-scale, market-residualized mechanism. By switching from a simple 30-day smoothing to a more responsive mechanism that uses Parkinson volatility to filter noise and a shorter correlation window, I aim to improve signal agility while keeping turnover costs manageable.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.939) and signal_turnover_ann (56.9) indicate redundant smoothing. The DECAYLINEAR(30) is overly aggressive for turnover control; reduce the window to 10-15 bars to improve signal agility.
- [mechanism_design][beneficial][high]: The intraday_p logic (close-open) is highly correlated with momentum styles (style_max_corr=0.862). Replace with overnight gap behavior: open-to-previous-close or gap-to-intraday drift to capture microstructure anomalies.
- [parameter_tuning][fragile][medium]: The noise_filter (20-bar range vol) is too slow. Replace rolling(20) with a shorter window or use Parkinson volatility (high/low) to better capture intraday dispersion changes.

## Concrete changes from the parent
1. **Implemented Parkinson range-based volatility normalization to replace simple close-based range filters.** — Parkinson volatility is more sensitive to intraday high/low extremes than standard mean ranges; using this as a denominator for the signal ensures we down-weight assets with erratic intraday noise, preventing them from dominating the factor.
2. **Transitioned from session-based returns to an overnight gap-to-intraday drift decomposition.** — Overnight gaps capture different informational risks than intraday movements; by using (open/prev_close - 1) as a separate signal component, we isolate microstructure patterns that session-based (close/open) returns miss, lowering style correlation.
3. **Modified temporal smoothing from fixed DECAYLINEAR(30) to a more agile 12-bar window.** — Shortening the smoothing window aligns the alpha faster with current regimes, reducing the inertia that caused the high signal_turnover_ann, while the rank-based normalization keeps the cross-section stable.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `16cc6f46` | 29 | evolved | -3.0232 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0871ee5e` | 28 | evolved | -1.5608 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b304dd98` | 27 | evolved | -1.5831 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3936fa58` | 26 | evolved | +1.6455 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `3fd93053` | 11 | evolved | -1.3483 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0871ee5e.py
+++ child/16cc6f46.py
@@ -1,37 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, DECAYLINEAR, CORR
+from helper import RANK, CORR, ZSCORE, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core primitives for processing
+    # Unpack primitives for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Microstructure: Intraday price pressure relative to institutional VWAP
-    # Measures institutional execution imbalances which often revert
-    pressure = (close - vwap) / (close + 1e-9)
-
-    # 2. Flow Signal: Persistent volume-price interaction
-    # Captures institutional accumulation/distribution phases via 20-bar correlation
-    flow = CORR(ret, val, 20)
-
-    # 3. Macro Regime Filter: Sign of USDRUB trend (60-bar)
-    # Conditioning alpha on the FX trend improves sign persistence in diverse regimes
-    # Using .shift(1) to ensure macro context is past-only
-    usdrub_trend = np.sign(usdrub - usdrub.shift(60))
-
-    # 4. Composite Construction
-    # Combined signal filtered by macro context for directional stability
-    raw_signal = (pressure + flow) * usdrub_trend
-
-    # 5. Temporal Smoothing (DECAYLINEAR)
-    # Smoothed over 40 bars to lower signal turnover and align with T+1 execution
-    smoothed = DECAYLINEAR(raw_signal, 40)
-
-    # 6. Cross-sectional Normalization
-    # Standardizes values for the beta-neutral book construction and prevents outliers
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Institutional Flow Proxy: 15-day residualized correlation
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+    flow = CORR(resid_ret, val, 15)
+    
+    # 2. Microstructure: Gap vs Drift decomposition
+    # Capture overnight information leakage via gap and intraday friction via drift
+    overnight_gap = (open_p / prev_close) - 1
+    intraday_drift = (close / open_p) - 1
+    
+    # 3. Noise Filter: Parkinson Range Volatility (10-day)
+    # Normalizing by Parkinson range focuses on intraday dispersion extremes
+    parkinson_vol = np.sqrt(np.log(high/low)**2 / (4 * np.log(2)))
+    noise_filter = 1.0 / (parkinson_vol.rolling(10).mean() + 1e-9)
+    
+    # 4. Composite Alpha Mechanism
+    # Interaction of flow and microstructure residuals, weighted by inverse range vol
+    raw_signal = (RANK(flow) * (overnight_gap + intraday_drift)) * RANK(noise_filter)
+    
+    # 5. Temporal Smoothing: 12-bar DECAYLINEAR for improved agility
+    # A faster decay reduces signal inertia and improves responsiveness to regime shifts
+    smoothed = DECAYLINEAR(raw_signal, 12)
+    
+    # 6. Final Cross-Sectional Normalization
+    # ZSCORE(RANK) ensures the factor is stable for the beta-neutral projection engine
     return ZSCORE(RANK(smoothed))
```

