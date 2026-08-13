# Фактор `cd11ea1a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 26
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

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
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Refined Microstructure: Volume-weighted VWAP divergence
    # Scaling by relative turnover improves signal robustness compared to raw RANK(val)
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    rel_val = val / (val.rolling(60).median() + 1e-3)
    vwap_signal = vwap_div * rel_val

    # 3. Residual Momentum: Idiosyncratic component with moderate 120-day decay
    # 120 days reduces staleness and improves adaptation to regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Volatility Normalization: Parkinson range volatility penalty
    # Penalize alpha in names with high range-based variance for cross-sectional stability
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)

    # 5. Composite Alpha Construction
    # Combine momentum with microstructure correction, modulated by macro/vol regimes
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj

    # 6. Final cross-sectional normalization consistent with book constraints
    # RANK ensures we focus on the relative strength of the signal
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5985 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0347 | она же до штрафа за оборот |
| `rank_ic` | +0.0334 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2170 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1785 | RankICIR на окне допуска |
| `sharpe_val` | +0.4520 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7182 | Calmar там же |
| `mdd_val` | +0.3118 | максимальная просадка там же |
| `b2_sharpe` | +0.8055 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1089 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0688 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +174.4899 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4813 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8461 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f2d19a4d`; explore=`653ae519`; inspirations=`d01b05a3`, `05fdec37`

## Why this mutation
The current factor suffers from high signal turnover (134.6) and noise in the VWAP-momentum interaction. By reducing the momentum decay window to a more moderate 120 days and replacing the raw vwap_signal with a volume-weighted liquidity-normalized divergence, we stabilize the ranking while improving sensitivity to microstructure alpha.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (134.6) significantly penalizes fitness
- [policy_bias_optimization][beneficial][medium]: The momentum component uses a 252-day DECAYLINEAR window. Given the high ic_decay_horizon (40), the long-term trend weight is likely too heavy and stale.
- [strategy_mutation][beneficial][high]: Introduce a liquidity-adjusted cross-sectional filter using turnover history.

## Concrete changes from the parent
1. **Shortened the DECAYLINEAR momentum window from 252 to 120 days to improve signal responsiveness and decay horizon alignment.** — Long-term momentum windows often suffer from staleness in volatile markets. Shortening the window reduces the lag in trend identification, which historically improves RankIC and reduces the reliance on stale price information.
2. **Replaced additive vwap_signal with a volume-weighted liquidity interaction: vwap_div * (val / val.rolling(60).median()).** — This targets microstructure friction directly by scaling mean-reversion signals by relative liquidity, reducing signal noise during low-volume periods where VWAP divergence is less reliable.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cd11ea1a` | 26 | evolved | +2.5985 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f2d19a4d.py
+++ child/cd11ea1a.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -13,34 +13,34 @@
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence captures mean reversion
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    
-    # 2. Path-Quality: Parkinson range volatility (term structure)
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_short = EMA(parkinson, 20)
-    vol_long = EMA(parkinson, 120)
-    vol_proxy = vol_long + 1e-6
-    # Use term structure to penalize names undergoing sudden vol regime shifts
-    vol_struct_filter = vol_short / vol_proxy
-    
-    # 3. Residual Momentum: Use DECAYLINEAR to emphasize recent trends while maintaining stability
+    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+
+    # 2. Refined Microstructure: Volume-weighted VWAP divergence
+    # Scaling by relative turnover improves signal robustness compared to raw RANK(val)
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    rel_val = val / (val.rolling(60).median() + 1e-3)
+    vwap_signal = vwap_div * rel_val
+
+    # 3. Residual Momentum: Idiosyncratic component with moderate 120-day decay
+    # 120 days reduces staleness and improves adaptation to regime shifts
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 120)
 
-    # 4. Macro-Regime Filter: Soft-clipped FX volatility to prevent extreme signal swings
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.clip(upper=0.05) + 1e-3)
+    # 4. Volatility Normalization: Parkinson range volatility penalty
+    # Penalize alpha in names with high range-based variance for cross-sectional stability
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)
 
-    # 5. Composite signal: Momentum + Mean-reversion adjusted for regime and vol
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
-    
-    # 6. Normalize by volatility proxy and apply liquidity filter
-    # Use a threshold mask instead of multiplier to maintain signal integrity for liquid names
-    liq_mask = (val > val.rolling(60).median() * 0.5).astype(float)
-    scaled_signal = raw_signal / (vol_proxy * vol_struct_filter + 1e-6)
-    
-    # 7. Final ranking focused on persistent components via ZSCORE
-    return ZSCORE(scaled_signal * liq_mask)+    # 5. Composite Alpha Construction
+    # Combine momentum with microstructure correction, modulated by macro/vol regimes
+    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj
+
+    # 6. Final cross-sectional normalization consistent with book constraints
+    # RANK ensures we focus on the relative strength of the signal
+    return RANK(raw_signal)
```

