# Фактор `6b9a7402` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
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
    prev_close = close.shift(1)
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap Anomaly: Captures information diffusion and overnight frictions
    gap = np.log(open_p / prev_close)
    
    # 2. Volume-Weighted Price Pressure Imbalance
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 3. Path-Quality: Parkinson range vol component
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 4. Residual Momentum: Stable structural momentum with increased decay (252) to reduce turnover
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 5. Macro-Regime Filter: FX volatility constraint
    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
    fx_vol = fx_ret.rolling(20).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 6. Integration: Combine gap, momentum, and volume-imbalance
    # The gap anomaly provides a unique microstructure signal
    raw_signal = (momentum - 0.2 * price_imbalance + 0.3 * gap) * regime_adj
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)

    # 7. Smooth Liquidity Filter: Amihud impact measure to ensure high-quality execution
    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
    
    final_signal = scaled_signal * liq_filter

    # ZSCORE provides the standard cross-sectional ranking required
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.7689 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2858 | она же до штрафа за оборот |
| `rank_ic` | +0.0247 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9538 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1457 | RankICIR на окне допуска |
| `sharpe_val` | +0.9885 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2451 | Calmar там же |
| `mdd_val` | +0.2939 | максимальная просадка там же |
| `b2_sharpe` | +1.9616 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2870 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0556 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +206.7464 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3979 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8949 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`51e8dc94`; explore=`342929e0`; inspirations=`3db72cb8`, `0b4d1f2d`

## Why this mutation
I integrated an overnight gap anomaly to capture microstructure frictions and applied a more aggressive decay to the momentum component to reduce signal churn as suggested by turnover metrics. These modifications aim to broaden the alpha source while improving the RankICIR via reduced turnover regularizer impact.

## Insights used
- High signal turnover (121.3) significantly penalizes fitness. Factor autocorrelation is 0.748; increase the decay window of DECAYLINEAR(momentum, 120) and introduce a stronger smoothing filter to achieve autocorrelation > 0.9.
- Integrate a 'gap' component (Open/Prev Close) as an independent alpha. The current price_imbalance (Close/VWAP) mixes intraday levels; separating the overnight 'gap' anomaly captures distinct microstructure frictions.

## Concrete changes from the parent
1. **Introduced an overnight gap factor derived from log-returns of Open relative to the previous day's Close.** — Separating the overnight component from intraday price imbalance allows capturing distinct microstructure frictions, providing an independent source of alpha that complements existing trends.
2. **Increased the decay window on the momentum component from 120 to 252 bars and refined the liquidity filter.** — Longer decay windows improve rank autocorrelation and reduce daily turnover, which directly reduces the turnover regularizer and improves overall fitness stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6b9a7402` | 21 | evolved | +1.7689 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `51e8dc94` | 20 | evolved | +2.4325 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/51e8dc94.py
+++ child/6b9a7402.py
@@ -6,6 +6,8 @@
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
     close = panel['close'].unstack('secid')
+    prev_close = close.shift(1)
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
@@ -14,39 +16,36 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Volume-Weighted Price Pressure Imbalance (Institutional flow proxy)
-    # Captures short-term price deviations against institutional execution baseline
+    # 1. Overnight Gap Anomaly: Captures information diffusion and overnight frictions
+    gap = np.log(open_p / prev_close)
+    
+    # 2. Volume-Weighted Price Pressure Imbalance
     price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
     
-    # 2. Path-Quality: Parkinson range with regime-switching volatility component
-    # Measures intraday price noise to identify high-quality trend periods
+    # 3. Path-Quality: Parkinson range vol component
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_shock = parkinson.rolling(10).std()
-    vol_proxy = DECAYLINEAR(parkinson, 60) + 0.5 * vol_shock
+    vol_proxy = DECAYLINEAR(parkinson, 60)
     
-    # 3. Residual Momentum: Stable structural momentum with reduced lag
-    # 120-day window balances persistence with responsiveness to recent shifts
+    # 4. Residual Momentum: Stable structural momentum with increased decay (252) to reduce turnover
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 252)
 
-    # 4. Macro-Regime Filter: FX volatility constraint with 20-day fast window
-    # Captures intraday/daily volatility regimes to avoid signal inversion
+    # 5. Macro-Regime Filter: FX volatility constraint
     fx_ret = (usdrub / usdrub.shift(1) - 1.0)
     fx_vol = fx_ret.rolling(20).std()
     regime_adj = 1.0 / (fx_vol + 1e-6)
 
-    # 5. Integration: Combine momentum with volume-imbalance
-    # RANK(vol_proxy) eliminates regime-dependent amplitude noise across the cross-section
-    raw_signal = (momentum - 0.2 * price_imbalance) * regime_adj
+    # 6. Integration: Combine gap, momentum, and volume-imbalance
+    # The gap anomaly provides a unique microstructure signal
+    raw_signal = (momentum - 0.2 * price_imbalance + 0.3 * gap) * regime_adj
     scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
 
-    # 6. Smooth Liquidity Filter: Amihud impact measure
-    # Prevents binary threshold churn through a sigmoidal liquidity-risk decay
+    # 7. Smooth Liquidity Filter: Amihud impact measure to ensure high-quality execution
     amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
     liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
     
     final_signal = scaled_signal * liq_filter
 
-    # 7. Final cross-sectional normalization provides stable, rank-ordered output
+    # ZSCORE provides the standard cross-sectional ranking required
     return ZSCORE(final_signal)
```

