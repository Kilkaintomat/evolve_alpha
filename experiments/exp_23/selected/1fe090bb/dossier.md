# Фактор `1fe090bb` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MIN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices, market context, and volume for signal generation
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate raw daily returns
    returns = adj_c.pct_change(1)
    
    # Compute 252-day trailing beta to facilitate idiosyncratic return extraction
    beta = REGBETA(returns, mkt_ret, 252)
    
    # Residualize returns to strip market-wide beta sensitivity
    # Focuses the model on stock-specific alpha potential
    residual_ret = returns - (beta.shift(1) * mkt_ret)
    
    # Replace binary up/down counts with magnitude-sensitive signed power
    # SIGNEDPOWER(x, 0.5) captures momentum intensity without being overwhelmed by outliers
    mag_signal = SIGNEDPOWER(residual_ret, 0.5)
    
    # Apply 60-bar decay-weighted window to improve persistence and decrease turnover
    # Larger windows favor slower, more stable long-only book transitions
    smoothed_signal = DECAYLINEAR(mag_signal, 60)
    
    # Path quality filter: Penalize stocks hitting local minima (extreme reversal zones)
    # TS_MIN helps avoid names trapped in deep, short-term drawdowns
    path_filter = (adj_c / TS_MIN(adj_c, 20)) - 1
    
    # Combine the persistence signal with the path-quality filter
    factor = smoothed_signal * path_filter
    
    # Normalize by trailing volume (relative to 60-bar median) to weight toward high-liquidity names
    # This ensures the final signal respects efficient market price discovery
    signal = factor * (vol / vol.rolling(60).median())
    
    # Final cross-sectional ranking to ensure stable book holdings
    return RANK(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6107 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8315 | она же до штрафа за оборот |
| `rank_ic` | +0.0221 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.1142 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2437 | RankICIR на окне допуска |
| `sharpe_val` | +1.0456 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2236 | Calmar там же |
| `mdd_val` | +0.3290 | максимальная просадка там же |
| `b2_sharpe` | +1.5413 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2781 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1088 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +88.3438 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8806 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9932 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`6303431d`; explore=`e7439d5d`; inspirations=`fcc75cf5`, `d995acf8`

## Why this mutation
This mutation introduces a path-quality filter using TS_MIN to stabilize returns, improves signal granularity with SIGNEDPOWER, and increases smoothing to reduce turnover costs. These changes directly address the identified poor recency performance and high turnover metrics from the parental lineage.

## Insights used
- [strategy_mutation][beneficial][high]: The signal uses a binary up/down count (residual_ret > 0). Replace this with a magnitude-based function like SIGNEDPOWER(residual_ret, 0.5) to better capture outlier information and improve RankIC.
- [turnover_optimization][beneficial][medium]: Current signal_turnover_ann is 59.2, incurring a 0.148 penalty. Increase the DECAYLINEAR window from 20 to 60 to stabilize rank autocorrelation and lower turnover costs.
- [strategy_mutation][beneficial][high]: The MARTINE_RECENCY is low (-1.638). Introduce a drawdown-based filter (e.g., using TS_MIN of the last 20 bars) to penalize stocks entering extreme price-reversal zones.

## Concrete changes from the parent
1. **Shifted from discrete binary signals to continuous magnitude-based signals using signed power transforms.** — Replacing binary up/down counts with SIGNEDPOWER(x, 0.5) retains the directionality while capturing the magnitude of idiosyncratic moves, which improves the information content of the signal for the ranking.
2. **Increased signal persistence windows to reduce turnover.** — Widening the DECAYLINEAR window from 20 to 60 bars stabilizes the rank autocorrelation, directly reducing annual gross turnover and the associated penalty on the overall fitness metric.
3. **Added a path-quality penalty filter based on localized drawdowns.** — Using TS_MIN over a 20-bar window as a multiplier penalizes stocks in extreme reversal zones, improving the Martin recency ratio by filtering out high-volatility, low-quality price action.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1fe090bb` | 9 | evolved | +1.6107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6303431d.py
+++ child/1fe090bb.py
@@ -1,40 +1,42 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import TS_MEAN, TS_STD, EMA, RANK
+from helper import TS_MEAN, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MIN, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack for cross-sectional processing
-    c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    # Extract prices, market context, and volume for signal generation
+    adj_c = panel['adj_close'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-
-    # 1. Microstructure: VWAP Deviation as an inefficiency proxy
-    # Captures price pressure against average trade execution price
-    vwap_spread = (vw - c) / (c + 1e-8)
     
-    # 2. Liquidity filter: Use volume rank to normalize spread without noise
-    # Rank-based liquidity avoids the volatility of raw ratio metrics
-    liq_rank = RANK(vol)
-    signal_mean_rev = vwap_spread * liq_rank
-
-    # 3. Trend Component: Add long-term trend following for regime robustness
-    # Prevents pure mean-reversion strategy from fighting structural rallies
-    long_trend = c / c.rolling(200).mean() - 1
+    # Calculate raw daily returns
+    returns = adj_c.pct_change(1)
     
-    # Combine mean reversion and trend signals
-    combined_signal = signal_mean_rev + (long_trend * 0.5)
-
-    # 4. Dynamic Scaling: Adapt signal to recent volatility regime
-    # Normalization by recent volatility keeps signal intensity consistent
-    volatility = TS_STD(ret, 20)
-    scaled_signal = combined_signal / (volatility + 1e-8)
-
-    # 5. Smoothing: Increase EMA window to optimize for turnover regulator
-    # 45-day window balances the turnover costs with signal decay
-    smoothed_signal = EMA(scaled_signal, 45)
-
-    # 6. Normalization: Use RANK to ensure cross-sectional robustness
-    # RANK is more outlier-resistant than ZSCORE, helping stabilize book holdings
-    return RANK(smoothed_signal)+    # Compute 252-day trailing beta to facilitate idiosyncratic return extraction
+    beta = REGBETA(returns, mkt_ret, 252)
+    
+    # Residualize returns to strip market-wide beta sensitivity
+    # Focuses the model on stock-specific alpha potential
+    residual_ret = returns - (beta.shift(1) * mkt_ret)
+    
+    # Replace binary up/down counts with magnitude-sensitive signed power
+    # SIGNEDPOWER(x, 0.5) captures momentum intensity without being overwhelmed by outliers
+    mag_signal = SIGNEDPOWER(residual_ret, 0.5)
+    
+    # Apply 60-bar decay-weighted window to improve persistence and decrease turnover
+    # Larger windows favor slower, more stable long-only book transitions
+    smoothed_signal = DECAYLINEAR(mag_signal, 60)
+    
+    # Path quality filter: Penalize stocks hitting local minima (extreme reversal zones)
+    # TS_MIN helps avoid names trapped in deep, short-term drawdowns
+    path_filter = (adj_c / TS_MIN(adj_c, 20)) - 1
+    
+    # Combine the persistence signal with the path-quality filter
+    factor = smoothed_signal * path_filter
+    
+    # Normalize by trailing volume (relative to 60-bar median) to weight toward high-liquidity names
+    # This ensures the final signal respects efficient market price discovery
+    signal = factor * (vol / vol.rolling(60).median())
+    
+    # Final cross-sectional ranking to ensure stable book holdings
+    return RANK(signal)
```

