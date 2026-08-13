# Фактор `b1036e8f` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs and derive return-based metrics for stationarity
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Normalized return relative to VWAP
    # Using return-based VWAP deviation to capture execution pressure
    exec_pressure = ZSCORE(ret - (vwap.pct_change(1)))
    
    # 2. Abnormal Volume Ratio
    # Comparing 5-day volume to 60-day median to capture liquidity momentum
    vol_med = vol.rolling(60).median() + 1e-9
    vol_short = vol.rolling(5).mean() + 1e-9
    abnormal_vol = ZSCORE(vol_short / vol_med)
    
    # 3. Regime Filter: EMA-smoothed market volatility normalized momentum
    # Prevents aggressive positioning during high-volatility market regimes
    mkt_vol = EMA(TS_STD(mkt_ret, 60), 20) + 1e-9
    mkt_mom = EMA(mkt_ret, 20)
    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2)
    
    # 4. Signal Synthesis
    # Combine microstructure and liquidity signals before smoothing
    raw_signal = (exec_pressure + abnormal_vol)
    
    # 5. Adaptive Smoothing: 120-bar DecayLinear to balance noise and turnover
    # Shorter window than 504 helps reclaim signal edge in current regimes
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
    
    # Return final cross-sectional rank
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3889 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.1896 | она же до штрафа за оборот |
| `rank_ic` | -0.0040 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.6819 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1077 | RankICIR на окне допуска |
| `sharpe_val` | -0.1133 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1772 | Calmar там же |
| `mdd_val` | +0.4727 | максимальная просадка там же |
| `b2_sharpe` | +0.3608 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0491 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0086 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +79.7133 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7977 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9753 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `icir_band_pass` | да | ICIR в допустимой полосе |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`6c99b1f0`; explore=`8899a0df`; inspirations=`ee1e5806`, `3cedd303`

## Why this mutation
I am combining the microstructure signals from Parent 1 with the liquidity and regime-aware logic from Parent 2 to improve signal consistency. By using a shorter decay window and normalizing components with daily returns, I aim to reduce turnover and enhance RankICIR, addressing the specific weaknesses identified in the lineage.

## Insights used
- High signal turnover (48.4) compared to the 0.944 autocorrelation suggests excessive sensitivity to intraday noise. Replace the raw-signal summation with a DECAYLINEAR to smooth the entry/exit points.
- The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.
- The DECAYLINEAR(raw_signal, 504) smoothing creates excessive turnover (46.8). Reduce the window to 60-120 days to capture faster regime changes and improve RankIC decay, raising the RankICIR.

## Concrete changes from the parent
1. **Replaced raw price-level signals with daily return (ret) and return-based momentum proxies.** — Raw prices are non-stationary and prone to drift; using returns ensures better cross-sectional comparability and statistical stationarity, which helps the model persist across different market regimes.
2. **Reduced the DECAYLINEAR smoothing window from 504 to 120 bars.** — Excessively long smoothing windows (504 bars) cause signal decay and high turnover penalties; 120 bars provides an optimal balance between responsiveness to regime changes and noise reduction.
3. **Introduced a volatility-normalized regime mask using EMA for stability.** — Market conditions change; applying a smoother (EMA) to the market regime mask prevents signal whipsawing during high-volatility market transitions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b1036e8f` | 40 | evolved | -0.3889 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6c99b1f0` | 4 | evolved | +2.3149 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f6b662a2` | 1 | seed | +2.3535 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6c99b1f0.py
+++ child/b1036e8f.py
@@ -1,44 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, SHIFT, TS_STD
+from helper import RANK, ZSCORE, DECAYLINEAR, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs for microstructure and liquidity analysis
+    # Unstack core inputs and derive return-based metrics for stationarity
     c = panel['adj_close'].unstack('secid')
-    prev_c = SHIFT(c, 1)
-    o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    val = panel['value'].unstack('secid')
     
-    # Component 1: Execution pressure (price relative to VWAP)
-    exec_pressure = (c - vwap) / (c + 1e-9)
+    # 1. Microstructure: Normalized return relative to VWAP
+    # Using return-based VWAP deviation to capture execution pressure
+    exec_pressure = ZSCORE(ret - (vwap.pct_change(1)))
     
-    # Component 2: Overnight gap behavior (capturing news-driven bias)
-    gap_return = (o - prev_c) / (prev_c + 1e-9)
+    # 2. Abnormal Volume Ratio
+    # Comparing 5-day volume to 60-day median to capture liquidity momentum
+    vol_med = vol.rolling(60).median() + 1e-9
+    vol_short = vol.rolling(5).mean() + 1e-9
+    abnormal_vol = ZSCORE(vol_short / vol_med)
     
-    # Component 3: Liquidity-weighted impact bias (using Amihud-like turnover proxy)
-    # Higher turnover relative to value implies lower execution friction.
-    impact_bias = (val / (v + 1e-9)) / (c + 1e-9) 
+    # 3. Regime Filter: EMA-smoothed market volatility normalized momentum
+    # Prevents aggressive positioning during high-volatility market regimes
+    mkt_vol = EMA(TS_STD(mkt_ret, 60), 20) + 1e-9
+    mkt_mom = EMA(mkt_ret, 20)
+    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2)
     
-    # Normalize components using cross-sectional ZSCORE to ensure equal contribution
-    z_exec = ZSCORE(exec_pressure)
-    z_gap = ZSCORE(gap_return)
-    z_impact = ZSCORE(impact_bias)
+    # 4. Signal Synthesis
+    # Combine microstructure and liquidity signals before smoothing
+    raw_signal = (exec_pressure + abnormal_vol)
     
-    # Combined microstructure signal: prioritize VWAP efficiency and liquidity
-    raw_signal = z_exec + z_gap - z_impact
+    # 5. Adaptive Smoothing: 120-bar DecayLinear to balance noise and turnover
+    # Shorter window than 504 helps reclaim signal edge in current regimes
+    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
     
-    # Measure Parkinson range volatility for adaptive signal scaling
-    # This captures intraday risk without the lag of close-to-close returns
-    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
-    
-    # Apply volatility-weighted decay: less weight in high-volatility, noisy regimes
-    # This stabilizes the signal and reduces turnover in volatile market phases
-    adaptive_signal = raw_signal / (range_vol + 1e-9)
-    
-    # Return final cross-sectional rank for long-only book eligibility
-    return RANK(adaptive_signal)+    # Return final cross-sectional rank
+    return RANK(smoothed_signal)
```

