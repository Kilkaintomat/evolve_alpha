# Фактор `710e4425` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Residual Momentum: Idiosyncratic component with long 252-day decay
    # Enforcing persistence to lower turnover
    beta = REGBETA(ret, mkt, 120)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 2. Lead-Lag Alpha: Beta to lagged market returns
    # Captures delayed response to market-wide information
    lagged_beta = REGBETA(ret, mkt.shift(1), 252)
    lead_lag = lagged_beta * mkt.rolling(5).mean()

    # 3. Microstructure: VWAP divergence with adaptive volume-weighting
    # Using rank-based volume scaling to focus on institutional activity
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 4. Volatility Regime: Parkinson range ratio for regime-aware scaling
    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
    vol_regime = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-6)
    
    # 5. Composite Alpha Construction
    # Combine momentum, lead-lag, and microstructure with volatility regime filtering
    raw_signal = (momentum + 0.5 * lead_lag - 0.1 * vwap_divergence) / (vol_regime + 0.5)
    
    # 6. Smooth Liquidity Interaction
    # Exponential rank-based liquidity filter to prioritize liquid names
    amihud = abs(ret) / (val + 1e-6)
    liq_filter = np.exp(-RANK(amihud.rolling(60).median()))
    final_signal = raw_signal * liq_filter

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2154 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4432 | она же до штрафа за оборот |
| `rank_ic` | +0.0309 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4247 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1602 | RankICIR на окне допуска |
| `sharpe_val` | +0.4900 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7633 | Calmar там же |
| `mdd_val` | +0.3152 | максимальная просадка там же |
| `b2_sharpe` | +1.3966 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2268 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0726 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +91.1568 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8904 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9261 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e6e8cf89`; explore=`b1c7bf58`; inspirations=`b8eb7054`, `35f2aa02`

## Why this mutation
I integrated a dynamic cross-sectional lead-lag mechanism (beta to lagged market returns) to capture structural anomalies distinct from residual momentum, while increasing the decay window to 252 days to address high signal turnover. By replacing binary liquidity filters with a smooth exponential liquidity interaction, I aim to preserve more investable universe while curbing the churn that contributed to high turnover regularizer penalties.

## Insights used
- turnover_optimization
- mechanism_expansion
- signal_decay

## Concrete changes from the parent
1. **Integrated cross-sectional lead-lag alpha by incorporating a rolling market-beta sensitivity to lagged market returns (REGBETA(ret, mkt.shift(1), 252)).** — Standard residual momentum often overlooks lead-lag effects caused by information diffusion delays; this mechanism explicitly targets that anomaly to provide an independent source of alpha.
2. **Increased signal decay windows to 252 days and shifted from static to volume-weighted continuous liquidity weighting.** — High turnover was identified as a primary drag on fitness; lengthening the decay memory reduces noise-driven rebalancing, and continuous liquidity weighting ensures the model smoothly scales exposure without hard regime jumps.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `710e4425` | 18 | evolved | +2.2154 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e6e8cf89.py
+++ child/710e4425.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,36 +12,35 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence smoothed to filter noise
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0)
+    # 1. Residual Momentum: Idiosyncratic component with long 252-day decay
+    # Enforcing persistence to lower turnover
+    beta = REGBETA(ret, mkt, 120)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 252)
+
+    # 2. Lead-Lag Alpha: Beta to lagged market returns
+    # Captures delayed response to market-wide information
+    lagged_beta = REGBETA(ret, mkt.shift(1), 252)
+    lead_lag = lagged_beta * mkt.rolling(5).mean()
+
+    # 3. Microstructure: VWAP divergence with adaptive volume-weighting
+    # Using rank-based volume scaling to focus on institutional activity
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+
+    # 4. Volatility Regime: Parkinson range ratio for regime-aware scaling
+    parkinson = np.log(np.maximum(high / (low + 1e-6), 1.0001))**2
+    vol_regime = TS_MEAN(parkinson, 20) / (TS_MEAN(parkinson, 252) + 1e-6)
     
-    # 2. Path-Quality: Parkinson range volatility normalized by trend R^2
-    # Parkinson range captures intraday vol more accurately than return-based std
-    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
-    vol_proxy = EMA(parkinson, 120)
+    # 5. Composite Alpha Construction
+    # Combine momentum, lead-lag, and microstructure with volatility regime filtering
+    raw_signal = (momentum + 0.5 * lead_lag - 0.1 * vwap_divergence) / (vol_regime + 0.5)
     
-    # 3. Residual Momentum: Idiosyncratic component with long-horizon decay
-    # 180-day decay window enforces persistence and reduces churn
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 180)
+    # 6. Smooth Liquidity Interaction
+    # Exponential rank-based liquidity filter to prioritize liquid names
+    amihud = abs(ret) / (val + 1e-6)
+    liq_filter = np.exp(-RANK(amihud.rolling(60).median()))
+    final_signal = raw_signal * liq_filter
 
-    # 4. Macro-tilt: Normalize by USDRUB volatility to adjust for regimes
-    # This reduces style correlation by conditioning on macro-risk
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-6)
-
-    # 5. Integrate momentum and microstructure
-    # Momentum is the primary driver, divergence is the microstructure adjustment
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
-    
-    # 6. Quality Filter: AMI-HUD based liquidity filter
-    # Rank-based filter ensures we only trade the most liquid, tradable assets
-    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
-    liq_filter = 1.0 - RANK(amihud)
-    
-    # 7. Final Normalization: Scale by vol and ZSCORE
-    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
-    return ZSCORE(scaled_signal)+    # 7. Final cross-sectional normalization consistent with book constraints
+    return ZSCORE(final_signal)
```

