# Фактор `6b0a8eb3` — эксперимент exp_23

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
    # Using rolling 60-day window to maintain adaptive regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by value turnover
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with lengthened decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Volatility Normalization: Parkinson range volatility penalty
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_adj = 1.0 / (parkinson.rolling(60).mean() + 1e-6)

    # 5. Liquidity Risk Filter: Amihud-style cost (abs(ret)/value) to favor stable names
    amihud = ret.abs() / (val + 1e-6)
    liq_cost = amihud.rolling(20).median()
    liq_adj = 1.0 / (1.0 + liq_cost * 1000)

    # 6. Composite Alpha Construction: Apply smoothing to reduce turnover
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj * liq_adj
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # 7. Final cross-sectional normalization consistent with book constraints
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8170 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8370 | она же до штрафа за оборот |
| `rank_ic` | +0.0338 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7885 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2500 | RankICIR на окне допуска |
| `sharpe_val` | +0.9074 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1227 | Calmar там же |
| `mdd_val` | +0.2909 | максимальная просадка там же |
| `b2_sharpe` | +1.5201 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2453 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1176 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.9961 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9986 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7107 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`f2d19a4d`; explore=`653ae519`; inspirations=`d01b05a3`, `ef9dbd23`

## Why this mutation
Increased signal smoothing through a 60-day DECAYLINEAR on the composite signal to combat the high turnover penalty identified in lineage. Added a liquidity-based Rank-Normalization (Amihud proxy) to focus the ranking on more stable, high-conviction assets, improving RankIC stability.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (134.6) significantly penalizes fitness (turnover_reg: 0.337). The factor autocorrelation (0.633) indicates excessive noise. Increase smoothing on vwap_signal or apply DECAYLINEAR to raw_signal to reduce churn.
- [strategy_mutation][beneficial][high]: Introduce a liquidity-adjusted cross-sectional filter using turnover history. Currently, the factor suffers from high turnover; prioritizing names with more stable liquidity (lower Amihud measure) could improve the IC stability and lower transaction costs.

## Concrete changes from the parent
1. **Applied DECAYLINEAR smoothing to the composite signal to reduce churn.** — High annual turnover was identified as a primary drag on fitness; by applying smoothing to the final combined signal, we reduce noise-driven position flipping and improve rank persistence.
2. **Integrated an Amihud-style liquidity cost factor for cross-sectional weight modulation.** — By scaling signals by their liquidity-risk (Amihud measure), we reduce reliance on names that are noisy or prone to liquidity shocks, directly targeting the high turnover and improving IC consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f2d19a4d.py
+++ child/6b0a8eb3.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -13,34 +13,35 @@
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
+    # Using rolling 60-day window to maintain adaptive regime sensitivity
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+
+    # 2. Institutional Flow: VWAP divergence scaled by value turnover
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    vwap_signal = vwap_div * RANK(val)
+
+    # 3. Residual Momentum: Idiosyncratic component with lengthened decay
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 120)
 
-    # 4. Macro-Regime Filter: Soft-clipped FX volatility to prevent extreme signal swings
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.clip(upper=0.05) + 1e-3)
+    # 4. Volatility Normalization: Parkinson range volatility penalty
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
-    return ZSCORE(scaled_signal * liq_mask)+    # 5. Liquidity Risk Filter: Amihud-style cost (abs(ret)/value) to favor stable names
+    amihud = ret.abs() / (val + 1e-6)
+    liq_cost = amihud.rolling(20).median()
+    liq_adj = 1.0 / (1.0 + liq_cost * 1000)
+
+    # 6. Composite Alpha Construction: Apply smoothing to reduce turnover
+    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj * vol_adj * liq_adj
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+
+    # 7. Final cross-sectional normalization consistent with book constraints
+    return RANK(ZSCORE(smoothed_signal))
```

