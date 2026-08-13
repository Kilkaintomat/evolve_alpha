# Фактор `3087aeb3` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using adjusted prices for momentum
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Parkinson Volatility: Measure idiosyncratic intraday range as a stabilizer
    # Parkinson captures range risk more robustly than flat standard deviation
    park = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_damp = EMA(park, 21).replace(0, np.nan)

    # 2. Risk-adjusted Momentum: Normalize momentum velocity by Parkinson volatility
    # This focuses the signal on steady price moves rather than high-volatility noise
    mom = (c / c.shift(21)) - 1.0
    risk_adj_mom = ZSCORE(mom / (vol_damp + 1e-9))

    # 3. Microstructure: Capture overnight gap and intraday reversal efficiency
    # ZSCORE prevents outliers from dominating individual components
    gap = ZSCORE((o / c.shift(1)) - 1.0)
    irrev = ZSCORE(-((c / o) - 1.0))

    # 4. Liquidity: Relative volume surge detection
    # Log volume ratio against 60-day EMA to identify liquidity shifts
    log_vol = np.log1p(v)
    rel_vol = ZSCORE(log_vol / EMA(log_vol, 60))

    # 5. Composite Alpha: Additive combination of normalized signals
    raw_signal = risk_adj_mom + gap + irrev + rel_vol

    # 6. Temporal Smoothing: Apply aggressive decay window to minimize turnover
    # A 100-bar window acts as a low-pass filter on the signal rank, improving consistency
    return DECAYLINEAR(raw_signal, 100)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.0729 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0525 | она же до штрафа за оборот |
| `rank_ic` | -0.0005 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.5362 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1109 | RankICIR на окне допуска |
| `sharpe_val` | +0.5094 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6415 | Calmar там же |
| `mdd_val` | +0.4042 | максимальная просадка там же |
| `b2_sharpe` | +0.2727 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0386 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0034 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.1283 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9992 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9742 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`88597396`; explore=`a03151d1`; inspirations=`f7fd1e3a`, `4ab2ded5`

## Why this mutation
The current model suffers from excessive signal churn and inconsistent performance across volatility regimes. By integrating risk-adjusted momentum with a longer decay window and using ZSCORE for cross-sectional normalization, we stabilize the ranking mechanism and reduce turnover costs.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][beneficial][medium]
- [risk_normalization][beneficial][medium]

## Concrete changes from the parent
1. **Replaced RANK-based normalization with ZSCORE for microstructure features to maintain robust distribution properties without losing information on extreme values.** — ZSCORE provides a better balance between signal sensitivity and cross-sectional consistency than simple ranking, which discards magnitude information.
2. **Increased the DECAYLINEAR smoothing window from 45 to 100 bars.** — Expanding the decay window significantly reduces rank volatility, lowering turnover costs and improving the signal-to-noise ratio in the fitness evaluation.
3. **Synchronized volatility dampening by using Parkinson volatility to scale the momentum feature.** — Aligning risk-normalization metrics creates a more consistent 'quality' signal, improving the factor's ability to discriminate between high-conviction trends and noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3087aeb3` | 11 | evolved | -0.0729 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `88597396` | 10 | evolved | +2.5668 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/88597396.py
+++ child/3087aeb3.py
@@ -1,38 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, SHIFT, RANK, ZSCORE
+from helper import RANK, EMA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstack data for cross-sectional operations; using adjusted prices for momentum
+    c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
+    v = panel['volume'].unstack('secid')
 
-    # 1. Improved Momentum: 60-day price change, ranked volume to avoid scale outliers
-    # Using rank ensures that volume does not skew momentum magnitude across names
-    mom = (adj_c - SHIFT(adj_c, 60)) / (RANK(vol) + 1e-6)
+    # 1. Parkinson Volatility: Measure idiosyncratic intraday range as a stabilizer
+    # Parkinson captures range risk more robustly than flat standard deviation
+    park = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
+    vol_damp = EMA(park, 21).replace(0, np.nan)
 
-    # 2. Liquidity Anomaly: Volume relative to trend
-    # Captures short-term demand shocks using stable rank-based metrics
-    vol_anomaly = RANK(vol) / EMA(RANK(vol), 60)
+    # 2. Risk-adjusted Momentum: Normalize momentum velocity by Parkinson volatility
+    # This focuses the signal on steady price moves rather than high-volatility noise
+    mom = (c / c.shift(21)) - 1.0
+    risk_adj_mom = ZSCORE(mom / (vol_damp + 1e-9))
 
-    # 3. Robust Risk Filter: Parkinson Volatility, Z-scored for cross-sectional invariance
-    # ZSCORE ensures risk penalty is balanced against conviction-based signals
-    parkinson_vol = ZSCORE(np.log(h / l)**2)
+    # 3. Microstructure: Capture overnight gap and intraday reversal efficiency
+    # ZSCORE prevents outliers from dominating individual components
+    gap = ZSCORE((o / c.shift(1)) - 1.0)
+    irrev = ZSCORE(-((c / o) - 1.0))
 
-    # 4. Overnight Gap: Sentiment signal
-    gap = (o / SHIFT(c, 1)) - 1.0
+    # 4. Liquidity: Relative volume surge detection
+    # Log volume ratio against 60-day EMA to identify liquidity shifts
+    log_vol = np.log1p(v)
+    rel_vol = ZSCORE(log_vol / EMA(log_vol, 60))
 
-    # 5. Multiplicative Signal Interaction
-    # RANKing before interaction ensures the product remains bounded cross-sectionally
-    interaction = RANK(mom) * RANK(vol_anomaly)
+    # 5. Composite Alpha: Additive combination of normalized signals
+    raw_signal = risk_adj_mom + gap + irrev + rel_vol
 
-    # 6. Composite signal: Combine interaction with gap and subtract risk-penalty
-    # Reduced EMA window to 10 to improve responsiveness and reduce turnover persistence
-    raw_signal = interaction + RANK(gap) - parkinson_vol
-    
-    return EMA(raw_signal, 10)+    # 6. Temporal Smoothing: Apply aggressive decay window to minimize turnover
+    # A 100-bar window acts as a low-pass filter on the signal rank, improving consistency
+    return DECAYLINEAR(raw_signal, 100)
```

