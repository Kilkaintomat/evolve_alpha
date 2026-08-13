# Фактор `cafa64ec` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SHIFT, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Price-to-VWAP divergence (mean-reversion indicator)
    # Normalizing with ZSCORE to allow safe cross-sectional aggregation
    pressure = ZSCORE((c - vwap) / (c + 1e-9))

    # 2. Overnight Gap: Capture liquidity shifts from market close to open
    # This captures overnight sentiment distinct from intraday trend data
    gap = ZSCORE((o / (c_prev + 1e-9)) - 1.0)
    
    # 3. Microstructure: Amihud-style illiquidity measure to penalize high-cost trades
    # We use this as a weight (inverse) to prioritize high-liquidity names
    amihud = np.abs(ret) / (val + 1e-9)
    liquidity_weight = 1.0 / (TS_MEAN(amihud, 20) + 1e-9)

    # 4. Integrated Signal Construction
    # Combine the microstructure pressure and gap with liquidity weighting
    raw_signal = (pressure + gap) * liquidity_weight

    # 5. Persistence Enforcement: DECAYLINEAR to balance responsiveness/turnover
    # A 30-day window provides a standard horizon for microstructure mean-reversion
    smoothed_alpha = DECAYLINEAR(raw_signal, 30)

    # 6. Final cross-sectional ranking
    # RANK ensures ordinal stability and normalization
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8207 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9865 | она же до штрафа за оборот |
| `rank_ic` | +0.0082 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6419 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1519 | RankICIR на окне допуска |
| `sharpe_val` | +0.7493 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8667 | Calmar там же |
| `mdd_val` | +0.3627 | максимальная просадка там же |
| `b2_sharpe` | +2.1158 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3692 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0831 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +66.3229 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9349 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9918 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f03adbcc`; explore=`41f17b6f`; inspirations=`9e5145f3`, `8253c0c7`

## Why this mutation
I am replacing the high-churn, style-crowded residual momentum signal with a microstructure-based price-volume interplay mechanism. By integrating VWAP divergence, overnight gaps, and Amihud liquidity weighting, I move away from trend-following and toward execution-friction anomalies that are inherently less correlated with standard momentum.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_design][beneficial][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Replaced RESI_T(close, 60) with a multi-factor microstructure signal comprising price-to-VWAP divergence, overnight gaps, and an Amihud-based liquidity filter.** — The original trend-following logic was style-crowded and prone to high turnover. By shifting to microstructure-based factors, we capture anomalies related to execution frictions and liquidity-driven price pressure, which are theoretically more robust and less correlated with standard momentum.
2. **Implemented an Amihud illiquidity weighting and DECAYLINEAR smoothing to explicitly manage turnover and execution costs.** — High turnover was a primary fitness constraint. Liquidity-based weighting penalizes illiquid or high-noise names, while DECAYLINEAR smoothing improves information decay horizons and reduces rapid signal flipping.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cafa64ec` | 17 | evolved | +0.8207 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f03adbcc` | 16 | evolved | +1.2259 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `0b6eb808` | 13 | evolved | +3.5795 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `6d3028d5` | 8 | evolved | -1.1130 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f03adbcc.py
+++ child/cafa64ec.py
@@ -1,39 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_MEAN
+from helper import RANK, DECAYLINEAR, SHIFT, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction
+    # Unstack data to wide format for cross-sectional processing
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = SHIFT(c, 1)
     v = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Normalized price divergence relative to VWAP
-    # Captured as (Close - VWAP) to represent liquidity-driven pressure
-    price_pressure = (c - vwap) / (c + 1e-9)
+    # 1. Microstructure: Price-to-VWAP divergence (mean-reversion indicator)
+    # Normalizing with ZSCORE to allow safe cross-sectional aggregation
+    pressure = ZSCORE((c - vwap) / (c + 1e-9))
 
-    # 2. Parkinson Volatility: Use the high-low range as a proxy for intraday volatility pressure
-    # Normalizing by volatility filters out noisy, erratic price moves
-    log_range = np.log(h / (l + 1e-9))
-    parkinson_vol = (log_range ** 2) / (4.0 * np.log(2.0))
-    vol_norm_pressure = price_pressure / (EMA(parkinson_vol, 60) + 1e-9)
-
-    # 3. Abnormal Volume for Liquidity Conditioning
-    # Signals are weighted by volume conviction relative to 60-day mean
-    adv60 = TS_MEAN(v, 60)
-    abn_vol = v / (adv60 + 1e-9)
+    # 2. Overnight Gap: Capture liquidity shifts from market close to open
+    # This captures overnight sentiment distinct from intraday trend data
+    gap = ZSCORE((o / (c_prev + 1e-9)) - 1.0)
+    
+    # 3. Microstructure: Amihud-style illiquidity measure to penalize high-cost trades
+    # We use this as a weight (inverse) to prioritize high-liquidity names
+    amihud = np.abs(ret) / (val + 1e-9)
+    liquidity_weight = 1.0 / (TS_MEAN(amihud, 20) + 1e-9)
 
     # 4. Integrated Signal Construction
-    # Combine volatility-normalized pressure with abnormal volume interaction
-    # This focuses on persistent mean-reverting pressure in high-conviction liquid periods
-    raw_signal = vol_norm_pressure * abn_vol
+    # Combine the microstructure pressure and gap with liquidity weighting
+    raw_signal = (pressure + gap) * liquidity_weight
 
-    # 5. Persistence Enforcement: 60-day EMA to balance responsiveness with turnover control
-    # Higher smoothing is critical to reduce the cost of T+1 execution lag
-    smoothed_alpha = EMA(raw_signal, 60)
+    # 5. Persistence Enforcement: DECAYLINEAR to balance responsiveness/turnover
+    # A 30-day window provides a standard horizon for microstructure mean-reversion
+    smoothed_alpha = DECAYLINEAR(raw_signal, 30)
 
     # 6. Final cross-sectional ranking
+    # RANK ensures ordinal stability and normalization
     return RANK(smoothed_alpha)
```

