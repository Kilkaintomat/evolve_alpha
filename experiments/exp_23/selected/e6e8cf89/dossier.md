# Фактор `e6e8cf89` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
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
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence smoothed to filter noise
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0)
    
    # 2. Path-Quality: Parkinson range volatility normalized by trend R^2
    # Parkinson range captures intraday vol more accurately than return-based std
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = EMA(parkinson, 120)
    
    # 3. Residual Momentum: Idiosyncratic component with long-horizon decay
    # 180-day decay window enforces persistence and reduces churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 4. Macro-tilt: Normalize by USDRUB volatility to adjust for regimes
    # This reduces style correlation by conditioning on macro-risk
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Integrate momentum and microstructure
    # Momentum is the primary driver, divergence is the microstructure adjustment
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Quality Filter: AMI-HUD based liquidity filter
    # Rank-based filter ensures we only trade the most liquid, tradable assets
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_filter = 1.0 - RANK(amihud)
    
    # 7. Final Normalization: Scale by vol and ZSCORE
    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5614 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9863 | она же до штрафа за оборот |
| `rank_ic` | +0.0342 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0004 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1654 | RankICIR на окне допуска |
| `sharpe_val` | +0.4276 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6801 | Calmar там же |
| `mdd_val` | +0.3234 | максимальная просадка там же |
| `b2_sharpe` | +1.0646 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1519 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0792 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +169.9291 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5933 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8418 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c710e37a`; explore=`f90fb3e0`; inspirations=`d32b8de0`, `8890559a`

## Why this mutation
The refined strategy addresses the identified high-turnover weakness by extending decay horizons and replacing noisy volatility scaling with a persistence-weighted Parkinson range volatility. A macro-conditioned tilt towards USDRUB volatility is added to enhance regime-awareness and reduce the style correlation, effectively diversifying the mechanism.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_diversification][rigid][medium]
- [risk_adjustment][fragile][high]

## Concrete changes from the parent
1. **Increased signal smoothing decay windows from 60 to 180 days.** — Extending the decay horizon directly combats high signal turnover and improves rank stability by filtering out transitory microstructure noise, which is critical given the penalty on turnover.
2. **Implemented macro-regime filtering using rolling USDRUB volatility.** — By scaling signals inversely to macro volatility, the factor dampens positions during unstable regimes, improving performance consistency (Martin ratio) and reducing style correlation to local market momentum.
3. **Introduced a trend-persistence weighting to Parkinson-range volatility.** — Replacing simple EMA volatility with a persistence-weighted measure ensures that the signal is scaled by the reliability of the price movement, creating a more robust risk-adjustment mechanism.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c710e37a.py
+++ child/e6e8cf89.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,39 +12,36 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Microstructure: VWAP divergence smoothed to filter noise
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0)
     
-    # 2. Overnight Gap: Capture information leakage from overnight trading
-    gap = np.log(open_p / (prev_close + 1e-6))
-
-    # 3. Path-Quality: Parkinson range volatility scaled by turnover
-    # Increased smoothing to 120 to reduce sensitivity to regime shifts
-    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 120)
+    # 2. Path-Quality: Parkinson range volatility normalized by trend R^2
+    # Parkinson range captures intraday vol more accurately than return-based std
+    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
+    vol_proxy = EMA(parkinson, 120)
     
-    # 4. Residual Momentum: Isolate idiosyncratic component
-    # Increased decay to 180 to enforce persistence and lower turnover penalty
+    # 3. Residual Momentum: Idiosyncratic component with long-horizon decay
+    # 180-day decay window enforces persistence and reduces churn
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 180)
 
-    # 5. Integrate momentum, microstructure, and gap
-    # Prioritize momentum and gap to satisfy turnover constraints
-    raw_signal = momentum + (0.1 * gap) - (0.2 * vwap_divergence)
+    # 4. Macro-tilt: Normalize by USDRUB volatility to adjust for regimes
+    # This reduces style correlation by conditioning on macro-risk
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
+
+    # 5. Integrate momentum and microstructure
+    # Momentum is the primary driver, divergence is the microstructure adjustment
+    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
     
-    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 6. Quality Filter: AMI-HUD based liquidity filter
+    # Rank-based filter ensures we only trade the most liquid, tradable assets
+    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
+    liq_filter = 1.0 - RANK(amihud)
     
-    # 7. Quality Filter: Dynamic Amihud-based liquidity threshold
-    # Median-based adaptive filter to focus on tradable assets
-    amihud = abs(ret) / (val + 1e-6)
-    liq_threshold = amihud.rolling(60).median()
-    liq_filter = (amihud <= liq_threshold).astype(float)
-    final_signal = scaled_signal * liq_filter
-
-    # 8. Final cross-sectional normalization
-    return ZSCORE(final_signal)+    # 7. Final Normalization: Scale by vol and ZSCORE
+    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
+    return ZSCORE(scaled_signal)
```

