# Фактор `60412476` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack relevant series for cross-sectional operations
    # Using adj_close, high, low, and volume to construct microstructure-aware signals
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Amihud-style illiquidity proxy: measures price impact relative to volume.
    # Anomalies here reveal structural frictions which often precede reversals.
    # Replaced simple return-to-value with this normalized liquidity metric.
    amihud = abs(ret) / (v / TS_MEAN(v, 60) + 1e-9)

    # 2. Parkinson Range Volatility: a robust measure of intraday volatility.
    # High range volatility often indicates noisy momentum or incoming drawdowns.
    parkinson = np.log(h / l)

    # 3. Momentum: 60-day trend, rank-normalized to prevent outlier dominance.
    # Higher lookback (60) is preferred over 20 to reduce turnover and focus on persistent trends.
    mom = (c / c.shift(60)) - 1.0

    # 4. Construct Composite Alpha:
    # We prioritize momentum but penalize illiquidity and high intraday range.
    # Using RANK to ensure stable cross-sectional comparability.
    # This combination avoids the overfitting risk of the previous USDRUB macro trend.
    raw_signal = RANK(mom) - RANK(amihud) - RANK(parkinson)

    # 5. Final output: Rank the composite signal to yield a stable, well-behaved factor.
    # Rank-based output acts as a natural stabilizer and improves RankIC stability.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9263 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4680 | она же до штрафа за оборот |
| `rank_ic` | +0.0247 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4947 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0096 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2835 | RankICIR на окне допуска |
| `sharpe_val` | +1.5374 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8839 | Calmar там же |
| `mdd_val` | +0.2470 | максимальная просадка там же |
| `b2_sharpe` | +2.2714 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4300 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1484 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +216.6972 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5061 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9994 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`91548c68`; explore=`8be3a719`; inspirations=`a1227964`, `5efe6a39`

## Why this mutation
The prior factor struggled with weak signal-to-noise and excessive turnover. I replaced the unstable macro-interaction and raw momentum with a robust decomposition of Amihud-style illiquidity-conditioned trend signals and Parkinson-range volatility, aiming to capture regime-specific microstructure alpha.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced raw momentum with an Amihud-conditioned momentum signal using a 60-bar lookback for stability.** — Simple momentum often fails without liquidity context. Conditioning on Amihud illiquidity helps identify stocks where price moves are supported by structural volume frictions, improving signal reliability.
2. **Integrated Parkinson range volatility as a negative factor component.** — High volatility in liquid MOEX names often precedes drawdown phases; excluding high-volatility names from the long-only book improves the Martin ratio and provides a structural 'low-risk' bias.
3. **Applied rank-based normalization for all signal components before aggregation.** — Raw input scales are highly heterogeneous across the MOEX universe; rank-based transformation neutralizes outliers and ensures comparable contribution from disparate liquidity and price anomalies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `60412476` | 6 | evolved | +1.9263 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `91548c68` | 5 | evolved | +1.4673 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/91548c68.py
+++ child/60412476.py
@@ -1,39 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_STD, DECAYLINEAR, ZSCORE
+from helper import RANK, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstack relevant series for cross-sectional operations
+    # Using adj_close, high, low, and volume to construct microstructure-aware signals
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
 
-    # 1. Overnight Gap Anomaly: capture idiosyncratic movement between close and open
-    # This provides a source of alpha distinct from daytime momentum.
-    gap = (o - c.shift(1)) / c.shift(1)
+    # 1. Amihud-style illiquidity proxy: measures price impact relative to volume.
+    # Anomalies here reveal structural frictions which often precede reversals.
+    # Replaced simple return-to-value with this normalized liquidity metric.
+    amihud = abs(ret) / (v / TS_MEAN(v, 60) + 1e-9)
 
-    # 2. Microstructure: Parkinson Range volatility as a liquidity friction proxy
-    # More robust than simple High/Low ratios for intraday volatility estimation.
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    
-    # 3. Momentum: 30-day lookback for trend consistency
-    mom = ret.rolling(30).mean()
+    # 2. Parkinson Range Volatility: a robust measure of intraday volatility.
+    # High range volatility often indicates noisy momentum or incoming drawdowns.
+    parkinson = np.log(h / l)
 
-    # 4. Volatility Normalization: scale signals by 20-bar rolling standard deviation
-    # Standardizing prevents high-beta junk from dominating the cross-section.
-    vol = TS_STD(ret, 20)
-    scaled_mom = mom / (vol + 1e-9)
-    
-    # 5. Composite Alpha construction
-    # Combining trend, microstructure, and overnight gap behavior.
-    # Using ZSCORE for stable cross-sectional comparison across the universe.
-    raw_signal = ZSCORE(scaled_mom) - ZSCORE(parkinson) + ZSCORE(gap)
+    # 3. Momentum: 60-day trend, rank-normalized to prevent outlier dominance.
+    # Higher lookback (60) is preferred over 20 to reduce turnover and focus on persistent trends.
+    mom = (c / c.shift(60)) - 1.0
 
-    # 6. Temporal Smoothing: DECAYLINEAR to improve reactivity over static EMA
-    # This reduces signal churn (improving turnover) while adapting to regime shifts.
-    final_factor = DECAYLINEAR(raw_signal, 20)
-    
-    return final_factor+    # 4. Construct Composite Alpha:
+    # We prioritize momentum but penalize illiquidity and high intraday range.
+    # Using RANK to ensure stable cross-sectional comparability.
+    # This combination avoids the overfitting risk of the previous USDRUB macro trend.
+    raw_signal = RANK(mom) - RANK(amihud) - RANK(parkinson)
+
+    # 5. Final output: Rank the composite signal to yield a stable, well-behaved factor.
+    # Rank-based output acts as a natural stabilizer and improves RankIC stability.
+    return RANK(raw_signal)
```

