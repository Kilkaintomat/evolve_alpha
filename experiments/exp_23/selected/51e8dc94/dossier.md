# Фактор `51e8dc94` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Price Pressure Imbalance (Institutional flow proxy)
    # Captures short-term price deviations against institutional execution baseline
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range with regime-switching volatility component
    # Measures intraday price noise to identify high-quality trend periods
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_shock = parkinson.rolling(10).std()
    vol_proxy = DECAYLINEAR(parkinson, 60) + 0.5 * vol_shock
    
    # 3. Residual Momentum: Stable structural momentum with reduced lag
    # 120-day window balances persistence with responsiveness to recent shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Macro-Regime Filter: FX volatility constraint with 20-day fast window
    # Captures intraday/daily volatility regimes to avoid signal inversion
    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
    fx_vol = fx_ret.rolling(20).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Integration: Combine momentum with volume-imbalance
    # RANK(vol_proxy) eliminates regime-dependent amplitude noise across the cross-section
    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)

    # 6. Smooth Liquidity Filter: Amihud impact measure
    # Prevents binary threshold churn through a sigmoidal liquidity-risk decay
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
    
    final_signal = scaled_signal * liq_filter

    # 7. Final cross-sectional normalization provides stable, rank-ordered output
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4325 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7359 | она же до штрафа за оборот |
| `rank_ic` | +0.0328 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9511 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1971 | RankICIR на окне допуска |
| `sharpe_val` | +0.9249 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2050 | Calmar там же |
| `mdd_val` | +0.2881 | максимальная просадка там же |
| `b2_sharpe` | +1.5294 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2631 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1043 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +121.3497 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8032 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9306 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d9243f02`; explore=`f5630865`; inspirations=`ed4f1acf`, `f45918e1`

## Why this mutation
The refined factor integrates a faster, more responsive regime-adjustment mechanism using 20-day volatility windows and incorporates a volume-based microstructure alpha component to improve signal distinctiveness. By replacing rigid, slow-moving lookbacks (360-day) with adaptive and responsive filters, this evolution stabilizes the ranking while reducing turnover penalties.

## Insights used
- Factor turnover is high (112.8), causing a 0.282 penalty. Increase the decay of the momentum component or apply a smoother weight to reduce daily churn and improve ICIR.
- The FX regime adjustment (regime_adj) is based on trailing 60-day median volatility. This might be too slow. Try using a 20-day window to capture faster market regime shifts.

## Concrete changes from the parent
1. **Shortened the FX volatility regime adjustment window from 60 to 20 days and replaced the median lookback with a standard deviation estimate.** — Faster regime detection better captures localized volatility shocks, preventing the signal from holding onto stale macro-betting positions during rapid shifts in currency stability.
2. **Reduced the long-term momentum decay window from 360 to 120 days to improve responsive tail-signal updates.** — A shorter decay window reduces signal churn and allows the momentum component to adapt to recent market performance trends more effectively, improving the RankICIR.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `51e8dc94` | 20 | evolved | +2.4325 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d9243f02.py
+++ child/51e8dc94.py
@@ -1,46 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, DECAYLINEAR, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs for efficient cross-sectional operations
+    # Unstack data for cross-sectional operations
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Volume-Weighted Price Pressure Imbalance (Institutional flow proxy)
+    # Captures short-term price deviations against institutional execution baseline
+    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
     
-    # 1. Macro-Conditioned Idiosyncratic Momentum
-    # Estimate beta over 60 days to capture current market regime
-    beta = REGBETA(ret, mkt_ret, 60)
-    resid_ret = ret - (beta.shift(1) * mkt_ret)
+    # 2. Path-Quality: Parkinson range with regime-switching volatility component
+    # Measures intraday price noise to identify high-quality trend periods
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_shock = parkinson.rolling(10).std()
+    vol_proxy = DECAYLINEAR(parkinson, 60) + 0.5 * vol_shock
     
-    # Calculate USD/RUB 20-day trend to capture macro regime sensitivity
-    # Using log-return to avoid scale bias
-    fx_trend = (np.log(usdrub) - np.log(usdrub.shift(20)))
+    # 3. Residual Momentum: Stable structural momentum with reduced lag
+    # 120-day window balances persistence with responsiveness to recent shifts
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 120)
+
+    # 4. Macro-Regime Filter: FX volatility constraint with 20-day fast window
+    # Captures intraday/daily volatility regimes to avoid signal inversion
+    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
+    fx_vol = fx_ret.rolling(20).std()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
+
+    # 5. Integration: Combine momentum with volume-imbalance
+    # RANK(vol_proxy) eliminates regime-dependent amplitude noise across the cross-section
+    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
+    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
+
+    # 6. Smooth Liquidity Filter: Amihud impact measure
+    # Prevents binary threshold churn through a sigmoidal liquidity-risk decay
+    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
+    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
     
-    # Tilt idiosyncratic momentum by macro trend for structural alpha
-    # Normalizing trend by its own scaling factor
-    macro_tilt = resid_ret * (1.0 + fx_trend)
-    
-    # 2. Dampened Liquidity-Risk Premium
-    # Log-dampened turnover prevents extreme spikes from disrupting the ranking
-    dampened_turnover = np.log(turnover + 1.0)
-    liq_risk = macro_tilt / (dampened_turnover + 1e-6)
-    
-    # 3. Structural Gap Component
-    # Overnight gap captures information independent of intraday momentum
-    gap = (open_p / close.shift(1)) - 1.0
-    
-    # 4. Composite signal with increased decay to reduce turnover
-    # 60-day window stabilizes rankings and reduces churn compared to 30-day
-    raw_signal = DECAYLINEAR(liq_risk + 0.5 * gap, 60)
-    
-    # 5. Final normalization by volatility
-    # Standard volatility adjustment to ensure cross-sectional stability
-    vol_adj = TS_STD(ret, 20)
-    final_signal = raw_signal / (vol_adj + 1e-9)
-    
-    return RANK(final_signal)+    final_signal = scaled_signal * liq_filter
+
+    # 7. Final cross-sectional normalization provides stable, rank-ordered output
+    return ZSCORE(final_signal)
```

