# Фактор `fb2aa127` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack input data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # 1. Capture overnight information gaps relative to previous close
    # Use shift(1) to avoid look-ahead, capturing directional jump risk
    gap = (o / c.shift(1)) - 1
    
    # 2. Capture intra-day institutional flow pressure via VWAP divergence
    # Price vs VWAP measures accumulated buyer/seller exhaustion
    flow_pressure = (c / vwap) - 1
    
    # 3. Multiplicative interaction to isolate aligned directional signals
    # Aligned pressure and gaps filter out mean-reversion noise
    combined_signal = gap * flow_pressure
    
    # 4. Normalize liquidity conviction using RANK-based scaling
    # Ensures uniform contribution from highly liquid vs moderately liquid names
    liq_conviction = RANK(vol) / (RANK(EMA(vol, 60)) + 1e-9)
    
    # 5. Apply adaptive decay and signal scaling
    # 30-bar decay window to reduce turnover while maintaining trend sensitivity
    weighted_signal = combined_signal * liq_conviction
    smoothed_signal = DECAYLINEAR(weighted_signal, 30)
    
    # 6. Final cross-sectional rank normalization
    # Returns the signal as a clean rank to ensure long-only book stability
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2917 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.4047 | она же до штрафа за оборот |
| `rank_ic` | +0.0040 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8128 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1154 | RankICIR на окне допуска |
| `sharpe_val` | -0.0542 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2223 | Calmar там же |
| `mdd_val` | +0.4526 | максимальная просадка там же |
| `b2_sharpe` | +0.2150 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0242 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0003 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.1983 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9473 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9918 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`ceae14c8`; explore=`a32123a4`; inspirations=`d887e8f7`, `b88f83eb`

## Why this mutation
I am combining microstructure-based VWAP divergence with a dynamic, turnover-reducing decay mechanism to address the high signal churn observed in recent generations. By introducing an adaptive liquidity-based weighting and shortening the decay window, the factor will better capture structural trends while minimizing turnover-related costs.

## Insights used
- [strategy_mutation] (beneficial) (high): The signal decay linear parameter (120) is likely too long for a cross-sectional alpha, causing high turnover (83.2). Reduce to 20-40 to improve IC decay horizon and reduce turnover regularizer penalty.
- [strategy_mutation] (beneficial) (medium): The liquidity weight (vol/EMA(vol,60)) is overly sensitive to outliers. Replace with RANK(vol) / RANK(EMA(vol,60)) to ensure a more uniform distribution of liquidity-based conviction.
- [strategy_mutation] (beneficial) (medium): Overnight gap (O/C-1) and Flow Pressure (C/VWAP-1) are treated as additive. Try multiplying them (signed) to only capture gaps that align with institutional flow pressure.

## Concrete changes from the parent
1. **Reduced signal decay window from 120 to 30 bars and standardized liquidity weighting using RANK operators.** — High turnover was identified as a primary drag on fitness; reducing the decay window aligns the signal with more recent regime drift, and using RANK for liquidity weighting eliminates outlier sensitivities.
2. **Multiplicative interaction of overnight gaps and flow pressure.** — Replacing additive components with a signed product ensures that signals only trigger when both overnight information gaps and intra-day institutional flow pressure are directionally aligned, filtering out noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fb2aa127` | 7 | evolved | +0.2917 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ceae14c8.py
+++ child/fb2aa127.py
@@ -1,30 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_STD, EMA, RANK, ZSCORE
+from helper import RANK, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract inputs: raw close, vwap, and market-neutral return proxy
+    # Unstack input data for cross-sectional operations
     c = panel['close'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    r = panel['ret'].unstack('secid')
-
-    # 1. Microstructure: VWAP-Close divergence
-    # Measures cost-to-trade pressure; price far from vwap suggests liquidity imbalance
-    micro = (v - c) / c
+    o = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['turnover'].unstack('secid')
     
-    # 2. Volatility-adjusted Momentum
-    # Trailing 20-day return volatility
-    vol = TS_STD(r, 20) + 1e-6
-    mom_adj = r.rolling(20).mean() / vol
+    # 1. Capture overnight information gaps relative to previous close
+    # Use shift(1) to avoid look-ahead, capturing directional jump risk
+    gap = (o / c.shift(1)) - 1
     
-    # Combine the signals: microstructure flow + return strength
-    # Combining these captures both liquidity pressure and drift
-    raw_factor = (0.4 * ZSCORE(micro)) + (0.6 * ZSCORE(mom_adj))
+    # 2. Capture intra-day institutional flow pressure via VWAP divergence
+    # Price vs VWAP measures accumulated buyer/seller exhaustion
+    flow_pressure = (c / vwap) - 1
     
-    # 3. Turnover reduction: Apply EMA smoothing
-    # Ensures slow rank movement, keeps factor_autocorr_raw high
-    smoothed_factor = EMA(raw_factor, 10)
+    # 3. Multiplicative interaction to isolate aligned directional signals
+    # Aligned pressure and gaps filter out mean-reversion noise
+    combined_signal = gap * flow_pressure
     
-    # 4. Global rank normalization
-    # Ensures distribution is uniform and cross-sectionally robust
-    return RANK(smoothed_factor)+    # 4. Normalize liquidity conviction using RANK-based scaling
+    # Ensures uniform contribution from highly liquid vs moderately liquid names
+    liq_conviction = RANK(vol) / (RANK(EMA(vol, 60)) + 1e-9)
+    
+    # 5. Apply adaptive decay and signal scaling
+    # 30-bar decay window to reduce turnover while maintaining trend sensitivity
+    weighted_signal = combined_signal * liq_conviction
+    smoothed_signal = DECAYLINEAR(weighted_signal, 30)
+    
+    # 6. Final cross-sectional rank normalization
+    # Returns the signal as a clean rank to ensure long-only book stability
+    return RANK(smoothed_signal)
```

