# Фактор `a2b92f48` — эксперимент exp_26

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
from helper import RANK, DECAYLINEAR, ZSCORE, TS_SUM, EMA

# Helper to calculate Parkinson Volatility
def get_parkinson_vol(high, low, window=20):
    # Captures range-based risk over a 20d window to improve robustness against transient noise
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Price from VWAP
    # Captures mean reversion pressure
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Institutional Conviction: Liquidity-weighted trend
    # Using DECAYLINEAR(120) to increase persistence and lower turnover
    weighted_ret = ret * vol
    trend = DECAYLINEAR(weighted_ret, 120) / (DECAYLINEAR(vol, 120) + 1e-9)

    # 3. Overnight Gap Factor
    # Captures structural price discovery outside of main trading hours
    overnight_gap = np.log(open_px / close.shift(1).replace(0, np.nan))
    gap_signal = EMA(overnight_gap, 10)
    
    # 4. Cross-sectional Risk Scaling using ZSCORE of Parkinson Volatility
    # Standardizing risk prevents over-dampening and ensures consistent cross-sectional impact
    asset_risk = get_parkinson_vol(h, l, 20)
    risk_gate = -ZSCORE(asset_risk)
    
    # 5. Signal Synthesis: Combine components
    # Rebalanced weights based on hierarchy of microstructure/gap/trend
    raw_signal = -RANK(pressure) + 0.5 * RANK(trend) + 0.5 * RANK(gap_signal)
    
    # Apply risk gate
    final_signal = raw_signal + risk_gate
    
    # 6. Final Normalization
    # ZSCORE keeps the factor stable for B2 projection
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.7246 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4160 | она же до штрафа за оборот |
| `rank_ic` | +0.0269 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7688 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0016 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2684 | RankICIR на окне допуска |
| `sharpe_val` | +0.5924 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0003 | Calmar там же |
| `mdd_val` | +0.2431 | максимальная просадка там же |
| `b2_sharpe` | +0.4818 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0817 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1319 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +123.4195 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8057 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9833 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`54aa56bb`; explore=`7f4d7f07`; inspirations=`3560185a`, `e6e93165`

## Why this mutation
I am introducing an overnight gap component to diversify the information source and utilizing a ZSCORE-based volatility scaling to address the current signal's over-sensitivity. This hybrid approach aims to reduce the high turnover cost while maintaining the strong microstructure-based alpha captured by the parent.

## Insights used
- [turnover_optimization][beneficial][high]
- [risk_scaling][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an overnight gap component (log(open/close_prev)) smoothed with a short-term EMA to capture structural structural re-adjustments.** — Overnight gaps often harbor distinct information compared to intraday microstructure movements, helping diversify the signal and potentially improving the information ratio.
2. **Replaced the simple 1/(1+risk) scaling with ZSCORE(risk) to standardize impact across the cross-section.** — Simple dampening can be overly aggressive for certain names. ZSCORE normalization ensures the relative risk impact is consistent across the 50-name cross-section, reducing the risk of extreme weight concentration.
3. **Increased the DECAYLINEAR smoothing window for the trend component from 60 to 120 bars.** — The current signal has high turnover (211). Increasing the smoothing window enhances persistence, directly targeting the high turnover_reg while keeping the core alpha mechanism intact.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a2b92f48` | 21 | evolved | -0.7246 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/54aa56bb.py
+++ child/a2b92f48.py
@@ -1,42 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_CORR, EMA, RANK, TS_STD, DECAYLINEAR
+from helper import RANK, DECAYLINEAR, ZSCORE, TS_SUM, EMA
+
+# Helper to calculate Parkinson Volatility
+def get_parkinson_vol(high, low, window=20):
+    # Captures range-based risk over a 20d window to improve robustness against transient noise
+    log_range = (np.log(high) - np.log(low)) ** 2
+    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market data to perform cross-sectional analysis
+    # Unstack core primitives
+    ret = panel['ret'].unstack('secid')
     close = panel['close'].unstack('secid')
-    adj_close = panel['adj_close'].unstack('secid')
     open_px = panel['open'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    
+    # 1. Microstructure Pressure: Divergence of Price from VWAP
+    # Captures mean reversion pressure
+    pressure = (close - vwap) / (close + 1e-9)
+    
+    # 2. Institutional Conviction: Liquidity-weighted trend
+    # Using DECAYLINEAR(120) to increase persistence and lower turnover
+    weighted_ret = ret * vol
+    trend = DECAYLINEAR(weighted_ret, 120) / (DECAYLINEAR(vol, 120) + 1e-9)
 
-    # 1. Price-Volume Correlation: microstructure momentum conviction proxy
-    price_ret = adj_close / adj_close.shift(1) - 1.0
-    pv_corr = TS_CORR(price_ret, volume, 60)
-
-    # 2. Overnight Gap Factor: captures structural investor habit anomalies
-    # Log gap better captures relative overnight returns
+    # 3. Overnight Gap Factor
+    # Captures structural price discovery outside of main trading hours
     overnight_gap = np.log(open_px / close.shift(1).replace(0, np.nan))
-    gap_signal = EMA(overnight_gap, 20)
-
-    # 3. Volatility regime differentiation: Range-based volatility (high-low)
-    # Normalizing by price to make it cross-sectionally comparable
-    range_vol = (high - low) / (close + 1e-9)
-
-    # 4. Regime Gate: Using market volatility to dampen signal during instability
-    # Market risk-off periods increase noise; dampen alpha signals accordingly
-    mkt_vol = TS_STD(mkt_ret, 60)
-    regime_gate = 1.0 / (1.0 + mkt_vol * 10)
-
-    # 5. Composite Factor Synthesis: RANK-based normalization
-    # Using RANK instead of ZSCORE to handle outliers and force distribution uniformity
-    # Applying regime_gate to the entire ensemble to reduce drawdown during crashes
-    raw_factor = (RANK(pv_corr) + RANK(gap_signal) - RANK(range_vol)) * regime_gate
-
-    # 6. Apply DECAYLINEAR (20) smoothing for information persistence
-    # This balances signal decay with turnover constraints
-    return DECAYLINEAR(raw_factor, 20)+    gap_signal = EMA(overnight_gap, 10)
+    
+    # 4. Cross-sectional Risk Scaling using ZSCORE of Parkinson Volatility
+    # Standardizing risk prevents over-dampening and ensures consistent cross-sectional impact
+    asset_risk = get_parkinson_vol(h, l, 20)
+    risk_gate = -ZSCORE(asset_risk)
+    
+    # 5. Signal Synthesis: Combine components
+    # Rebalanced weights based on hierarchy of microstructure/gap/trend
+    raw_signal = -RANK(pressure) + 0.5 * RANK(trend) + 0.5 * RANK(gap_signal)
+    
+    # Apply risk gate
+    final_signal = raw_signal + risk_gate
+    
+    # 6. Final Normalization
+    # ZSCORE keeps the factor stable for B2 projection
+    return ZSCORE(final_signal)
```

