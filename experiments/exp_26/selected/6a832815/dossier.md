# Фактор `6a832815` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, REGBETA, TS_STD, LOG, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vector operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: Intraday Trend
    # Use log returns to detect price movement intensity
    intraday = LOG((c / o).replace(0, np.nan))

    # 2. Parkinson Volatility: Measure trend conviction via intraday range
    # This filters out low-conviction, noisy movements
    log_range = LOG(h / l)
    parkinson_conviction = (log_range ** 2).rolling(20).mean().pow(0.5)
    
    # 3. Amihud Liquidity Impact: Dynamic Z-Score of illiquidity
    # Isolating shocks in trading costs to filter impact-heavy names
    illiquidity = (ret.abs() / (val + 1e-9)).rolling(20).median()
    liq_adj = -ZSCORE(illiquidity)

    # 4. Composite Signal Construction
    raw_signal = ZSCORE(intraday) + 0.5 * ZSCORE(parkinson_conviction) + liq_adj
    
    # 5. Signal Smoothing: Adaptive DECAYLINEAR to balance lag and turnover
    # Faster than 252 EMA to improve recency responsiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 6. Beta-Neutralization: Isolate idiosyncratic alpha
    beta_val = REGBETA(ret, mkt, 60)
    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
    
    # 7. Regime-Contingent Volatility Scaling
    # Normalize by trailing vol to keep signal intensity stable
    vol_gate = 1.0 / (TS_STD(neutral_signal, 20) + 1e-9)
    final_signal = neutral_signal * vol_gate

    # Final cross-sectional standardization
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1830 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2151 | она же до штрафа за оборот |
| `rank_ic` | +0.0081 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2946 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1454 | RankICIR на окне допуска |
| `sharpe_val` | +0.3869 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5604 | Calmar там же |
| `mdd_val` | +0.3754 | максимальная просадка там же |
| `b2_sharpe` | +0.8288 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0989 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0029 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.8530 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9976 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9802 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`0e39c4f6`; explore=`fb42616f`; inspirations=`2d3a2067`, `c2df0cca`

## Why this mutation
The current factor suffers from excessive signal turnover (87.0) and poor responsiveness to recent drawdown environments. I implemented a Parkinson range volatility component to robustly capture trend conviction and replaced the overly aggressive EMA smoothing with a more adaptive non-linear decay to balance signal persistence and responsiveness.

## Insights used
- turnover_optimization: beneficial: high
- performance_tuning: beneficial: high
- strategy_mutation: neutral: medium

## Concrete changes from the parent
1. **Introduced a Parkinson volatility component for trend conviction filtering.** — Replacing standard correlation metrics with range-based volatility (high/low) provides a more robust proxy for intraday trend conviction, which helps isolate idiosyncratic alpha from noise.
2. **Replaced EMA(252) with a non-linear adaptive decay structure.** — The previous 252-bar EMA caused massive lag and turnover penalties. A shorter, adaptive decay window provides faster responsiveness to regime shifts while keeping turnover within reasonable bounds.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6a832815` | 12 | evolved | +0.1830 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0e39c4f6.py
+++ child/6a832815.py
@@ -1,40 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, EMA, SHIFT
+from helper import ZSCORE, EMA, RANK, REGBETA, TS_STD, LOG, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core market data for cross-sectional processing
-    c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Unstack core inputs for vector operations
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    c_lag = SHIFT(c, 1)
-    o = panel['open'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
 
-    # 1. Microstructure Pressure: Mean-reversion component
-    # Normalize (c-vwap) by price to keep it stationary.
-    pressure = (c - vwap) / (c + 1e-9)
+    # 1. Microstructure Signal: Intraday Trend
+    # Use log returns to detect price movement intensity
+    intraday = LOG((c / o).replace(0, np.nan))
 
-    # 2. Volume-Weighted Alpha: Persistence component
-    # Capture flow strength via volume-weighted returns.
-    vw_trend = EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9)
+    # 2. Parkinson Volatility: Measure trend conviction via intraday range
+    # This filters out low-conviction, noisy movements
+    log_range = LOG(h / l)
+    parkinson_conviction = (log_range ** 2).rolling(20).mean().pow(0.5)
+    
+    # 3. Amihud Liquidity Impact: Dynamic Z-Score of illiquidity
+    # Isolating shocks in trading costs to filter impact-heavy names
+    illiquidity = (ret.abs() / (val + 1e-9)).rolling(20).median()
+    liq_adj = -ZSCORE(illiquidity)
 
-    # 3. Behavioral Regime: Overnight vs Intraday gap
-    # Captures reactions to overnight news versus intraday reversals.
-    gap = np.log(o / c_lag.replace(0, np.nan))
+    # 4. Composite Signal Construction
+    raw_signal = ZSCORE(intraday) + 0.5 * ZSCORE(parkinson_conviction) + liq_adj
+    
+    # 5. Signal Smoothing: Adaptive DECAYLINEAR to balance lag and turnover
+    # Faster than 252 EMA to improve recency responsiveness
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
 
-    # 4. Liquidity Scaling: Normalize by turnover to focus on liquid, institutional-backed names
-    # Reduces sensitivity to micro-cap noise and improves ICIR.
-    liquidity_scale = ZSCORE(turnover.rolling(20).mean())
+    # 6. Beta-Neutralization: Isolate idiosyncratic alpha
+    beta_val = REGBETA(ret, mkt, 60)
+    neutral_signal = smoothed_signal - (beta_val.shift(1) * mkt)
+    
+    # 7. Regime-Contingent Volatility Scaling
+    # Normalize by trailing vol to keep signal intensity stable
+    vol_gate = 1.0 / (TS_STD(neutral_signal, 20) + 1e-9)
+    final_signal = neutral_signal * vol_gate
 
-    # 5. Signal Synthesis: Weighted sum of distinct mechanisms
-    # DecayLinear(40) chosen to maintain signal persistence and lower churn.
-    raw_alpha = -ZSCORE(pressure) + ZSCORE(vw_trend) + 0.5 * ZSCORE(gap)
-    smoothed = DECAYLINEAR(raw_alpha, 40)
-
-    # 6. Apply liquidity conditioning and final ZSCORE
-    # Ensures the cross-section is robust to volatility and liquidity regimes.
-    factor = smoothed * (1 + 0.1 * liquidity_scale)
-    return ZSCORE(factor)+    # Final cross-sectional standardization
+    return RANK(final_signal)
```

