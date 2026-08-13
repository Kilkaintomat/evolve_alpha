# Фактор `5d4ceb45` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 27
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SIGNEDPOWER, TS_STD, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack close and open for price-based signal components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')

    # 1. Non-linear intraday pressure: (Close - VWAP) / Close with SIGNEDPOWER curvature
    # SIGNEDPOWER(1.5) focuses the signal on extreme liquidity imbalances
    raw_pressure = (c - vwap) / (c + 1e-9)
    intraday_pressure = ZSCORE(SIGNEDPOWER(raw_pressure, 1.5))

    # 2. Volatility-floor normalized overnight gap
    # Prevents signal explosion in calm markets by using a constant floor in volatility normalization
    raw_gap = (o / (c_prev + 1e-9)) - 1.0
    gap_vol = TS_STD(raw_gap, 20) + 0.005
    gap = ZSCORE(raw_gap / gap_vol)

    # 3. Additive signal fusion 
    # Combining components additively after Z-scoring ensures balanced influence across the cross-section
    raw_signal = intraday_pressure + gap

    # 4. Smoothing to stabilize turnover
    # Using EMA(20) to capture persistent alpha trends while keeping rank autocorrelation high
    smoothed_alpha = EMA(raw_signal, 20)

    # Return the final ranked cross-section for the long-only book
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6869 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4702 | она же до штрафа за оборот |
| `rank_ic` | +0.0062 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5302 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1503 | RankICIR на окне допуска |
| `sharpe_val` | +0.4912 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5920 | Calmar там же |
| `mdd_val` | +0.4081 | максимальная просадка там же |
| `b2_sharpe` | +1.3251 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2112 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0690 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +86.6614 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8930 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9e5145f3`; explore=`a18713e0`; inspirations=`2bad61d4`, `39ca3e48`

## Why this mutation
I have replaced the noisy, inefficient multiplicative interaction of four signals with a robust, additive ZSCORE-based architecture. To address the high turnover and signal decay issues noted in the lineage, I introduced a non-linear curvature for intraday pressure and a more stable, volatility-floor normalized overnight gap measure.

## Insights used
- strategy_mutation
- policy_bias_optimization
- mechanism_design

## Concrete changes from the parent
1. **Transitioned from multiplicative signal fusion to additive ZSCORE components to prevent outlier dominance and signal cancellation.** — Multiplicative signals are highly sensitive to zeros and noise amplification; additive ZSCORE normalization ensures each component contributes equally to the signal formation.
2. **Implemented non-linear curvature for intraday pressure using SIGNEDPOWER and a volatility-floor normalization for the overnight gap.** — SignedPower allows the model to capture extreme microstructure deviations more effectively, while the volatility floor prevents the gap signal from exploding during low-volatility regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5d4ceb45` | 27 | evolved | -0.6869 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9e5145f3` | 25 | evolved | +2.9114 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9b2cbdbe` | 15 | evolved | +2.5610 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9024d363` | 14 | evolved | +0.0337 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `96cf0863` | 9 | evolved | -0.9643 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9e5145f3.py
+++ child/5d4ceb45.py
@@ -1,38 +1,33 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT, ZSCORE, TS_STD, TS_MEAN
+from helper import RANK, ZSCORE, SIGNEDPOWER, TS_STD, SHIFT, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction: Unstacking to wide format for cross-sectional processing
+    # Unpack close and open for price-based signal components
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     c_prev = SHIFT(c, 1)
-    v = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
 
-    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
-    # Using ZSCORE to normalize the cross-sectional impact of divergence
-    intraday_pressure = ZSCORE((c - vwap) / (c + 1e-9))
+    # 1. Non-linear intraday pressure: (Close - VWAP) / Close with SIGNEDPOWER curvature
+    # SIGNEDPOWER(1.5) focuses the signal on extreme liquidity imbalances
+    raw_pressure = (c - vwap) / (c + 1e-9)
+    intraday_pressure = ZSCORE(SIGNEDPOWER(raw_pressure, 1.5))
 
-    # 2. Overnight Gap: Captures liquidity shifts from close to open
-    # Using ZSCORE to ensure it aligns with other components
-    gap = ZSCORE((o / (c_prev + 1e-9)) - 1.0)
-    
-    # 3. Liquidity/Trend Conditioning: Correlation between returns and volume
-    # Scaled by volume stability to filter out erratic, low-liquidity signals
-    vol_stability = 1.0 / (TS_STD(v, 20) / (TS_MEAN(v, 20) + 1e-9) + 1e-9)
-    ret_vol_corr = TS_CORR(ret, v, 20)
+    # 2. Volatility-floor normalized overnight gap
+    # Prevents signal explosion in calm markets by using a constant floor in volatility normalization
+    raw_gap = (o / (c_prev + 1e-9)) - 1.0
+    gap_vol = TS_STD(raw_gap, 20) + 0.005
+    gap = ZSCORE(raw_gap / gap_vol)
 
-    # 4. Integrated Signal Construction
-    # Combined signals and apply a volume-stability filter to reduce noise
-    raw_signal = (intraday_pressure + gap) * ret_vol_corr * vol_stability
+    # 3. Additive signal fusion 
+    # Combining components additively after Z-scoring ensures balanced influence across the cross-section
+    raw_signal = intraday_pressure + gap
 
-    # 5. Persistence Enforcement: Reduced DECAYLINEAR window to 45 days
-    # Balances responsiveness and turnover, moving away from 60-day extreme persistence
-    smoothed_alpha = DECAYLINEAR(raw_signal, 45)
+    # 4. Smoothing to stabilize turnover
+    # Using EMA(20) to capture persistent alpha trends while keeping rank autocorrelation high
+    smoothed_alpha = EMA(raw_signal, 20)
 
-    # 6. Final cross-sectional ranking
-    # RANK ensures ordinal stability and normalization of the final output
+    # Return the final ranked cross-section for the long-only book
     return RANK(smoothed_alpha)
```

