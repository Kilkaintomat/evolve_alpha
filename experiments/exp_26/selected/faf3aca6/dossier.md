# Фактор `faf3aca6` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

# Helper to compute volatility regime scaling
def get_relative_parkinson(h, l, window=60):
    # Calculates range-based volatility normalized by its 60-day mean
    log_range = (np.log(h) - np.log(l)) ** 2
    vol = np.sqrt(log_range / (4.0 * np.log(2.0)))
    mean_vol = vol.rolling(window).mean()
    return vol / (mean_vol + 1e-9)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Price divergence from VWAP
    # Captures intraday mean reversion pressure
    pressure = -(close - vwap) / (close + 1e-9)
    
    # 2. Information Flow: Overnight gap
    # Captures jump risk and structural habit anomalies
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    
    # 3. Volume-weighted Flow Velocity (Conviction Proxy)
    # Normalizing volume by price interaction to identify impulsive vs. structural liquidity moves
    flow = (ret * vol) / (vwap + 1e-9)
    
    # 4. Composite signal generation
    # Combine diverse alpha sources with cross-sectional ZSCORE to normalize impact
    raw_signal = ZSCORE(pressure) + 0.5 * ZSCORE(gap) + 0.8 * ZSCORE(flow)
    
    # 5. Adaptive Risk Scaling
    # Normalize by relative Parkinson volatility to damp noise in high-volatility regimes
    rel_vol = get_relative_parkinson(h, l, 60)
    weighted_signal = raw_signal / (1.0 + rel_vol)
    
    # 6. Signal persistence/aggression balance
    # 10d DECAYLINEAR improves responsiveness vs 60d, reducing lag while maintaining stability
    smoothed = DECAYLINEAR(weighted_signal, 10)
    
    # Final cross-sectional rank for B2 projection
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0902 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1412 | она же до штрафа за оборот |
| `rank_ic` | +0.0011 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.5656 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1528 | RankICIR на окне допуска |
| `sharpe_val` | -0.1964 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1096 | Calmar там же |
| `mdd_val` | +0.4894 | максимальная просадка там же |
| `b2_sharpe` | -1.1486 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1750 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0295 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +92.5724 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8738 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9844 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`7f4d7f07`; explore=`3560185a`; inspirations=`54aa56bb`, `3311ee17`

## Why this mutation
I am combining the microstructure pressure signal with volume-weighted flow velocity and an overnight gap component to capture multi-scale alpha. Adaptive risk-scaling through relative Parkinson volatility ensures the strategy remains robust across different volatility regimes, while the updated DECAYLINEAR window balances signal responsiveness with turnover costs.

## Insights used
- turnover_optimization
- risk_scaling
- strategy_mutation

## Concrete changes from the parent
1. **Implemented relative Parkinson volatility scaling by normalizing current range against its 60-day mean.** — Static scaling proved too dampening; relative normalization allows the model to adjust risk sensitivity based on local volatility regimes, improving robustness during spikes.
2. **Integrated overnight gap (open-close) and volume-weighted flow velocity (price * volume / vwap).** — Diversifying information sources beyond simple price-VWAP divergence reduces dependency on a single microstructure anomaly and captures distinct investor behaviors.
3. **Shortened the DECAYLINEAR smoothing window from 60 to 10 bars.** — The high autocorr parent suffered from excessive persistence; shortening the window increases signal agility to capture faster alpha and lower the turnover penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `faf3aca6` | 21 | evolved | -0.0902 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7f4d7f07` | 20 | evolved | +1.4034 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `77157663` | 14 | evolved | +0.8174 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2046a81c` | 10 | evolved | +0.5933 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7f4d7f07.py
+++ child/faf3aca6.py
@@ -1,41 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, ZSCORE, TS_SUM
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
-# Helper to calculate Parkinson Volatility
-def get_parkinson_vol(high, low, window=20):
-    # Captures range-based risk over a 20d window to improve robustness against transient noise
-    log_range = (np.log(high) - np.log(low)) ** 2
-    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9
+# Helper to compute volatility regime scaling
+def get_relative_parkinson(h, l, window=60):
+    # Calculates range-based volatility normalized by its 60-day mean
+    log_range = (np.log(h) - np.log(l)) ** 2
+    vol = np.sqrt(log_range / (4.0 * np.log(2.0)))
+    mean_vol = vol.rolling(window).mean()
+    return vol / (mean_vol + 1e-9)
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core primitives
+    # Unstack core primitives for cross-sectional processing
     ret = panel['ret'].unstack('secid')
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     vol = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     
-    # 1. Microstructure Pressure: Divergence of Price from VWAP
-    # Captures intraday mean reversion pressure instead of crowded momentum
-    pressure = (close - vwap) / (close + 1e-9)
+    # 1. Microstructure: Price divergence from VWAP
+    # Captures intraday mean reversion pressure
+    pressure = -(close - vwap) / (close + 1e-9)
     
-    # 2. Institutional Conviction: Liquidity-weighted trend
-    # Using DECAYLINEAR(60) reduces turnover and increases signal persistence relative to EMA
-    weighted_ret = ret * vol
-    trend = DECAYLINEAR(weighted_ret, 60) / (DECAYLINEAR(vol, 60) + 1e-9)
+    # 2. Information Flow: Overnight gap
+    # Captures jump risk and structural habit anomalies
+    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
     
-    # 3. Cross-sectional Risk Scaling using Parkinson Volatility
-    # Scales signals by inverse individual stock risk to stabilize the cross-section
-    asset_risk = get_parkinson_vol(h, l, 20)
-    risk_gate = 1.0 / (1.0 + asset_risk)
+    # 3. Volume-weighted Flow Velocity (Conviction Proxy)
+    # Normalizing volume by price interaction to identify impulsive vs. structural liquidity moves
+    flow = (ret * vol) / (vwap + 1e-9)
     
-    # 4. Signal Synthesis: Combine components with risk-gate
-    # Rebalance to favor microstructure pressure and trend
-    raw_signal = (-RANK(pressure) + RANK(trend)) * risk_gate
+    # 4. Composite signal generation
+    # Combine diverse alpha sources with cross-sectional ZSCORE to normalize impact
+    raw_signal = ZSCORE(pressure) + 0.5 * ZSCORE(gap) + 0.8 * ZSCORE(flow)
     
-    # 5. Final Normalization
-    # ZSCORE keeps the factor cross-sectionally stable for B2 projection
-    return ZSCORE(raw_signal)+    # 5. Adaptive Risk Scaling
+    # Normalize by relative Parkinson volatility to damp noise in high-volatility regimes
+    rel_vol = get_relative_parkinson(h, l, 60)
+    weighted_signal = raw_signal / (1.0 + rel_vol)
+    
+    # 6. Signal persistence/aggression balance
+    # 10d DECAYLINEAR improves responsiveness vs 60d, reducing lag while maintaining stability
+    smoothed = DECAYLINEAR(weighted_signal, 10)
+    
+    # Final cross-sectional rank for B2 projection
+    return RANK(smoothed)
```

