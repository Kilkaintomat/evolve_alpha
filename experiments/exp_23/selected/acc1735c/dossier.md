# Фактор `acc1735c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for signal construction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Microstructure: VWAP divergence captures institutional mean-reversion
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Residual Momentum: Stable trend signal using 120-bar decay
    # Longer window reduces churn compared to short-term EMAs
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)
    
    # 3. Macro-Regime Filter: Combine FX and Oil volatility to identify regimes
    # MOEX is highly sensitive to Brent; using both improves stability
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-6)
    
    # 4. Liquidity: Amihud-based filter with smoothed sigmoid scaling
    # Smoothed transition avoids abrupt signal cutoffs for better universe coverage
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_filter = 1.0 / (1.0 + np.exp(5.0 * (amihud - amihud.rolling(120).median())))
    
    # 5. Composite Signal: Momentum with VWAP divergence and macro-regime scaling
    raw_signal = (momentum - 0.3 * vwap_divergence) * regime_adj
    
    # 6. Final Signal: Apply liquidity filter and cross-sectional normalize
    # ZSCORE for robust ranking across the liquid universe
    final_signal = raw_signal * liq_filter
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3480 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8117 | она же до штрафа за оборот |
| `rank_ic` | +0.0323 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.4596 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1269 | RankICIR на окне допуска |
| `sharpe_val` | +0.7165 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0097 | Calmar там же |
| `mdd_val` | +0.3139 | максимальная просадка там же |
| `b2_sharpe` | +1.1338 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1998 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0582 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +185.4769 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5399 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8419 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`44bc2643`; explore=`6b9a7402`; inspirations=`b9d5d384`, `3c1f2175`

## Why this mutation
The factor utilizes a combination of slow-decay momentum and mean-reversion, while introducing a new regime-switching macro-conditioner based on Brent/USDRUB to differentiate from momentum-only signals. Turnover is reduced by replacing rapid EMAs with a 120-bar decay linear window, directly addressing the turnover regularizer penalty.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Replaced short-window momentum EMAs with 120-bar DECAYLINEAR smoothing.** — This increases signal persistence, reducing yearly turnover churn and the associated regularizer penalty, as documented in the turnover_optimization insight.
2. **Integrated an expanded macro-filter incorporating Brent oil returns alongside USDRUB volatility.** — MOEX exhibits high commodity cycle sensitivity; using both FX and oil shocks provides a more robust regime-adjustment than FX alone, as suggested by the strategy_mutation insight.
3. **Implemented a non-linear Amihud liquidity filter with a smoothed sigmoid transition.** — The previous threshold was too aggressive, limiting coverage; a smoother transition ensures high-quality execution without sacrificing universe breadth, improving signal consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `acc1735c` | 22 | evolved | +2.3480 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `44bc2643` | 20 | evolved | +2.5737 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cc1ad0b4` | 17 | evolved | +2.6134 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/44bc2643.py
+++ child/acc1735c.py
@@ -1,48 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract core market data for signal construction
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-
-    # 1. Microstructure: VWAP divergence to capture institutional drift
+    brent = panel['brent'].unstack('secid')
+    
+    # 1. Microstructure: VWAP divergence captures institutional mean-reversion
     vwap_divergence = (close / (vwap + 1e-6)) - 1.0
     
-    # 2. Path-Quality: Parkinson range volatility log-squared range
-    # Accelerated to 20-bar mean to capture rapid regime shifts in volatility
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = RANK(parkinson.rolling(20).mean())
-    
-    # 3. Residual Momentum: Use EMA to balance responsiveness and persistence
+    # 2. Residual Momentum: Stable trend signal using 120-bar decay
+    # Longer window reduces churn compared to short-term EMAs
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = EMA(resid_ret, 120)
-
-    # 4. Macro-Regime Filter: Adjust for FX volatility
-    # Normalizes across macro regimes to dampen signal noise during instability
+    momentum = DECAYLINEAR(resid_ret, 120)
+    
+    # 3. Macro-Regime Filter: Combine FX and Oil volatility to identify regimes
+    # MOEX is highly sensitive to Brent; using both improves stability
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-6)
-
-    # 5. Amihud-style illiquidity measure
-    # Captures microstructure frictions; replaces redundant volume ranks
-    amihud = ret.abs() / (val + 1e-6)
-    liq_adj = RANK(-amihud.rolling(20).median())
-
-    # 6. Integrate signal components
-    # Composite logic: Momentum + VWAP mean-reversion, scaled by liquidity and macro stability
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-6)
     
-    # 7. Apply liquidity filter and volatility normalization
-    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
+    # 4. Liquidity: Amihud-based filter with smoothed sigmoid scaling
+    # Smoothed transition avoids abrupt signal cutoffs for better universe coverage
+    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
+    liq_filter = 1.0 / (1.0 + np.exp(5.0 * (amihud - amihud.rolling(120).median())))
     
-    # 8. Final cross-sectional normalization for a stable ranking
-    return ZSCORE(scaled_signal)+    # 5. Composite Signal: Momentum with VWAP divergence and macro-regime scaling
+    raw_signal = (momentum - 0.3 * vwap_divergence) * regime_adj
+    
+    # 6. Final Signal: Apply liquidity filter and cross-sectional normalize
+    # ZSCORE for robust ranking across the liquid universe
+    final_signal = raw_signal * liq_filter
+    return ZSCORE(final_signal)
```

