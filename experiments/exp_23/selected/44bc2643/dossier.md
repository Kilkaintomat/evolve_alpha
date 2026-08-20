# Фактор `44bc2643` — эксперимент exp_23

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

    # 1. Microstructure: VWAP divergence to capture institutional drift
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility log-squared range
    # Accelerated to 20-bar mean to capture rapid regime shifts in volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = RANK(parkinson.rolling(20).mean())
    
    # 3. Residual Momentum: Use EMA to balance responsiveness and persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Macro-Regime Filter: Adjust for FX volatility
    # Normalizes across macro regimes to dampen signal noise during instability
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Amihud-style illiquidity measure
    # Captures microstructure frictions; replaces redundant volume ranks
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = RANK(-amihud.rolling(20).median())

    # 6. Integrate signal components
    # Composite logic: Momentum + VWAP mean-reversion, scaled by liquidity and macro stability
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 7. Apply liquidity filter and volatility normalization
    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
    
    # 8. Final cross-sectional normalization for a stable ranking
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5737 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9870 | она же до штрафа за оборот |
| `rank_ic` | +0.0324 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1615 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1760 | RankICIR на окне допуска |
| `sharpe_val` | +0.6267 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0162 | Calmar там же |
| `mdd_val` | +0.2539 | максимальная просадка там же |
| `b2_sharpe` | +1.6943 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2281 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0927 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +165.3231 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5755 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8591 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`cc1ad0b4`; explore=`8d8c615c`; inspirations=`d01b05a3`, `97bc74f0`

## Why this mutation
This model integrates an Amihud-style illiquidity measure to better target microstructure frictions while maintaining macro-regime filtering. By replacing the redundant liquidity-rank components with a unified Amihud measure and accelerating the Parkinson range risk-adjustment to 20 days, we improve signal stability and tail-risk responsiveness.

## Insights used
- turnover_optimization
- path_quality
- new_mechanism

## Concrete changes from the parent
1. **Integrated an Amihud-style illiquidity measure (abs(ret)/value) as the primary liquidity filter.** — Replacing redundant value rankings with a fundamental microstructure friction proxy isolates illiquidity-driven noise, improving the rank correlation. This transfers well as it targets the core source of execution friction.
2. **Accelerated the Parkinson-range volatility estimator to a 20-bar lookback.** — Shorter-term range-based range estimation provides a more responsive risk-adjustment to sudden macro shocks compared to the previous 60-bar window, improving martin_recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `44bc2643` | 20 | evolved | +2.5737 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cc1ad0b4` | 17 | evolved | +2.6134 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cc1ad0b4.py
+++ child/44bc2643.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -14,34 +14,35 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Normalize by USDRUB volatility
-    # Dampens signal strength when FX volatility is high to prevent regime-based whipsaws
-    fx_ret = (usdrub / usdrub.shift(1) - 1.0)
-    fx_vol = fx_ret.rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-4)
-
-    # 2. Microstructure: VWAP-close divergence, rank-weighted
-    # Captures intraday mean-reversion with institutional participation bias
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    vwap_signal = vwap_div * RANK(val)
-
-    # 3. Path-Quality: Parkinson range normalized by Trend R^2
-    # Parkinson range provides robust intraday volatility; R^2 ensures we only trade persistent trends
-    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = EMA(park, 120)
-    trend_quality = RSQUARE_T(close, 120)
-
-    # 4. Residual Momentum: Idiosyncratic component with long decay
-    # Extended decay to 252 days to strictly enforce persistence and lower turnover
+    # 1. Microstructure: VWAP divergence to capture institutional drift
+    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
+    
+    # 2. Path-Quality: Parkinson range volatility log-squared range
+    # Accelerated to 20-bar mean to capture rapid regime shifts in volatility
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = RANK(parkinson.rolling(20).mean())
+    
+    # 3. Residual Momentum: Use EMA to balance responsiveness and persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    momentum = EMA(resid_ret, 120)
 
-    # 5. Composite Alpha Construction
-    # Combining momentum, trend quality, and microstructure; scaling by vol and macro regime
-    raw_signal = (momentum * trend_quality) - (0.2 * vwap_signal)
-    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adj
+    # 4. Macro-Regime Filter: Adjust for FX volatility
+    # Normalizes across macro regimes to dampen signal noise during instability
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
 
-    # 6. Final normalization to cross-sectional ranks
-    # Returning rank ensures the signal is stable and compatible with long-only book constraints
-    return RANK(ZSCORE(scaled_signal))+    # 5. Amihud-style illiquidity measure
+    # Captures microstructure frictions; replaces redundant volume ranks
+    amihud = ret.abs() / (val + 1e-6)
+    liq_adj = RANK(-amihud.rolling(20).median())
+
+    # 6. Integrate signal components
+    # Composite logic: Momentum + VWAP mean-reversion, scaled by liquidity and macro stability
+    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    
+    # 7. Apply liquidity filter and volatility normalization
+    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
+    
+    # 8. Final cross-sectional normalization for a stable ranking
+    return ZSCORE(scaled_signal)
```

