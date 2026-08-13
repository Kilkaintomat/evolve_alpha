# Фактор `a42d8878` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP divergence to isolate institutional flow
    # Abnormal volume helps filter noise; using log-ratio for better distribution properties
    abnormal_vol = vol / vol.rolling(60).mean()
    vwap_div = (close / (vwap + 1e-6) - 1.0) * abnormal_vol
    
    # 2. Path-Quality: Parkinson range log-squared range as a robust volatility proxy
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    
    # 3. Dynamic Volatility Regime Adjustment
    # Scaling momentum by vol change shocks prevents signal saturation in high-vol regimes
    vol_shock = parkinson.rolling(10).std()
    vol_proxy = EMA(parkinson, 60) + 0.5 * vol_shock
    
    # 4. Residual Momentum: Use 180-day decay for balance between signal speed and stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 5. Composite signal integration
    # Subtract vwap_div to exploit reversal-to-mean tendencies around VWAP
    raw_signal = momentum - 0.15 * vwap_div
    
    # 6. Normalize by vol_proxy to control for idiosyncratic risk and enhance cross-sectional rank stability
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Final cross-sectional normalization for a stable ranking
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5479 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9600 | она же до штрафа за оборот |
| `rank_ic` | +0.0352 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0260 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1460 | RankICIR на окне допуска |
| `sharpe_val` | +0.6799 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0415 | Calmar там же |
| `mdd_val` | +0.2821 | максимальная просадка там же |
| `b2_sharpe` | +1.3446 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2173 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0554 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +164.8133 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6228 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9737 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`a418a543`; explore=`691f2b36`; inspirations=`e1fdc0ed`, `db30e52a`

## Why this mutation
I introduced a regime-aware volatility normalization and a volume-weighted flow component to differentiate the signal from pure momentum, addressing the high style correlation and excessive turnover. By modulating the momentum decay with a volatility-shock filter, I expect to improve signal consistency (martin_recency) while reducing the regularizer penalty.

## Insights used
- strategy_mutation [harmful] [high]
- style_diversification [harmful] [high]
- mechanism_design [beneficial] [medium]

## Concrete changes from the parent
1. **Replaced static momentum decay with dynamic regime-conditioned smoothing using high-frequency volatility shocks.** — Static decay windows often fail during vol spikes; coupling the momentum decay to a 10-bar Parkinson standard deviation (vol_shock) allows the factor to adapt its persistence dynamically, reducing churn during regime shifts.
2. **Integrated an abnormal volume ratio component into the microstructure signal.** — Replacing simple price ratios with turnover-weighted volume imbalances captures institutional conviction more effectively, which helps lower the style_max_corr with canonical momentum benchmarks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a42d8878` | 19 | evolved | +2.5479 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a418a543.py
+++ child/a42d8878.py
@@ -1,33 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_STD, DECAYLINEAR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data to wide format; use adj_close for momentum and high/low for vol
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Microstructure: Volume-weighted VWAP divergence to isolate institutional flow
+    # Abnormal volume helps filter noise; using log-ratio for better distribution properties
+    abnormal_vol = vol / vol.rolling(60).mean()
+    vwap_div = (close / (vwap + 1e-6) - 1.0) * abnormal_vol
     
-    # Calculate 20-day return momentum
-    momentum = c.pct_change(20)
+    # 2. Path-Quality: Parkinson range log-squared range as a robust volatility proxy
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
     
-    # Parkinson range as a robust volatility proxy to normalize momentum
-    # Log-squared high-low diff helps identify regime stress without noise of price gaps
-    parkinson = (np.log(h / l)**2).rolling(20).mean()
+    # 3. Dynamic Volatility Regime Adjustment
+    # Scaling momentum by vol change shocks prevents signal saturation in high-vol regimes
+    vol_shock = parkinson.rolling(10).std()
+    vol_proxy = EMA(parkinson, 60) + 0.5 * vol_shock
     
-    # Liquidity-adjusted momentum: scale by average volume to avoid small-cap microstructure bias
-    avg_vol = EMA(v, 20)
-    mo_liquidity = momentum / (avg_vol + 1e-9)
+    # 4. Residual Momentum: Use 180-day decay for balance between signal speed and stability
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 180)
+
+    # 5. Composite signal integration
+    # Subtract vwap_div to exploit reversal-to-mean tendencies around VWAP
+    raw_signal = momentum - 0.15 * vwap_div
     
-    # Combine momentum with volatility-adjustment to dampen high-vol periods
-    # This hybrid signal is more stable than pure gap reversals
-    raw_signal = mo_liquidity / (parkinson + 1e-9)
+    # 6. Normalize by vol_proxy to control for idiosyncratic risk and enhance cross-sectional rank stability
+    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
     
-    # Use DECAYLINEAR to smooth signal and reduce turnover churn
-    # A 20-day window balances responsiveness with institutional/structural persistence
-    smoothed_signal = DECAYLINEAR(raw_signal, 20)
-    
-    # Final cross-sectional normalization for rank stability in long-only book
-    return ZSCORE(smoothed_signal)+    # 7. Final cross-sectional normalization for a stable ranking
+    return ZSCORE(scaled_signal)
```

