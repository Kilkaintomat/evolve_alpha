# Фактор `9d9b51f8` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, TS_STD, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for return-based microstructure analysis
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Component 1: Execution pressure (return-based deviation from vwap)
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # Component 2: Beta-neutral residual return
    # Estimate beta using 252 days and correct the return
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_ret = ret - beta.shift(1) * mkt_ret
    
    # Component 3: Liquidity-weighted impact (using turnover normalized by return)
    # Normalizing turnover by price to ensure scale-neutrality
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
    
    # Normalize components using ZSCORE to maintain cross-sectional consistency
    # Combine microstructure signals with residual alpha
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias)
    
    # Use Parkinson range volatility to measure regime-specific noise
    # We use a longer 120-day window to better differentiate market regimes
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(120).mean()
    
    # Scale signal by volatility and apply DECAYLINEAR smoothing
    # DECAYLINEAR helps reduce turnover by giving more weight to recent consistent trends
    adaptive_signal = raw_signal / (parkinson_vol + 1e-9)
    smoothed_signal = DECAYLINEAR(adaptive_signal, 60)
    
    # Return final rank for long-only book eligibility
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1829 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2030 | она же до штрафа за оборот |
| `rank_ic` | +0.0173 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2068 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2268 | RankICIR на окне допуска |
| `sharpe_val` | +0.8010 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1551 | Calmar там же |
| `mdd_val` | +0.2555 | максимальная просадка там же |
| `b2_sharpe` | +1.3372 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1968 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0252 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.0316 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9993 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9529 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3513d9ee`; explore=`6c99b1f0`; inspirations=`8a90f8b8`, `33e19dc7`

## Why this mutation
The current signal suffers from high turnover and poor beta-neutral performance. I introduced a beta-residual correction using REGBETA to isolate alpha from market exposure and added DECAYLINEAR smoothing to explicitly penalize high-churn, noisy signals, moving toward the required turnover targets while preserving the microstructure anomaly.

## Insights used
- High signal turnover (48.4) compared to the 0.944 autocorrelation suggests excessive sensitivity to intraday noise. Replace the raw-signal summation with a DECAYLINEAR to smooth the entry/exit points.
- The negative b2_net_pnl suggests the factor performs poorly in market-neutral settings. Introduce a beta-residual correction using REGBETA(c, mkt_ret, 252) to isolate alpha from index exposure.
- The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.

## Concrete changes from the parent
1. **Implemented a beta-residual correction by regressing stock returns against the market return over a 252-day window.** — This isolates the stock-specific alpha from index beta exposure, which is critical for improving the B2 beta-neutral book performance, as evidenced by the negative historical B2 PnL.
2. **Transitioned from raw price levels to daily returns and used DECAYLINEAR to smooth the signal.** — Using returns ensures stationarity, preventing drift from price scales, while DECAYLINEAR addresses the high-turnover problem by providing a more stable, information-decay-aware weighting of historical signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9d9b51f8` | 5 | evolved | +2.1829 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3513d9ee.py
+++ child/9d9b51f8.py
@@ -1,33 +1,43 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, EMA, TS_STD
-from seed_pools.ops import SMA_CN, RSQUARE_T
+import numpy as np
+from helper import RANK, ZSCORE, SHIFT, TS_STD, REGBETA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    c = panel["close"].unstack("secid")
-    v = panel["volume"].unstack("secid")
+    # Extract core inputs for return-based microstructure analysis
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
     
-    # Parent 1 mechanism: range-based price-volume interaction
-    # Measures relative price change normalized by volume
-    range_factor = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-6)
+    # Component 1: Execution pressure (return-based deviation from vwap)
+    exec_pressure = (c - vwap) / (c + 1e-9)
     
-    # Parent 2 mechanism: trend linearity over rolling window
-    # Measures how well price fits a linear trend
-    trend_factor = RSQUARE_T(c, 60)
+    # Component 2: Beta-neutral residual return
+    # Estimate beta using 252 days and correct the return
+    beta = REGBETA(ret, mkt_ret, 252)
+    alpha_ret = ret - beta.shift(1) * mkt_ret
     
-    # Combine factors: interaction between relative range and trend linearity
-    # Multiplicative interaction creates a signal that is high only when
-    # both range movement and trend consistency exist
-    raw_signal = range_factor * trend_factor
+    # Component 3: Liquidity-weighted impact (using turnover normalized by return)
+    # Normalizing turnover by price to ensure scale-neutrality
+    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
     
-    # Volatility normalization to manage drawdown sensitivity
-    # Division by 20-day std dev dampens signal impact in volatile regimes
-    v_vol = TS_STD(panel["ret"].unstack("secid"), 20)
-    vol_scaled = raw_signal / (v_vol + 1e-6)
+    # Normalize components using ZSCORE to maintain cross-sectional consistency
+    # Combine microstructure signals with residual alpha
+    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias)
     
-    # Apply EMA smoothing (60 days) to reduce turnover and increase signal persistence
-    # The high turnover in Parent 1 (84.4) is mitigated by this smoothing
-    return EMA(vol_scaled, 60)+    # Use Parkinson range volatility to measure regime-specific noise
+    # We use a longer 120-day window to better differentiate market regimes
+    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(120).mean()
+    
+    # Scale signal by volatility and apply DECAYLINEAR smoothing
+    # DECAYLINEAR helps reduce turnover by giving more weight to recent consistent trends
+    adaptive_signal = raw_signal / (parkinson_vol + 1e-9)
+    smoothed_signal = DECAYLINEAR(adaptive_signal, 60)
+    
+    # Return final rank for long-only book eligibility
+    return RANK(smoothed_signal)
```

