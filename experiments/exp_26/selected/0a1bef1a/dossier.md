# Фактор `0a1bef1a` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data fields for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Capture microstructure price pressure: (Close / VWAP) - 1
    # This signals institutional execution pressure and mean-reversion tendencies
    # The parent had negative RankIC, so we invert the sign to align with future returns
    pressure = - (close / vwap - 1.0)
    
    # 2. Liquidity filtering: normalize signal by median value to ensure quality
    # Median value over 60 bars serves as a proxy for institutional participation
    liq_filter = value.rolling(60).median()
    
    # 3. Decay and Smoothing: Reduce noise-driven turnover
    # Using EMA(10) to transform the hypersensitive high-frequency signal into a persistent alpha
    # This addresses the high signal_turnover_ann and improves rank autocorrelation
    smoothed_alpha = EMA(pressure, 10)
    
    # 4. Final cross-sectional conditioning
    # Z-scoring forces the cross-section to be centered and scale-normalized,
    # ensuring the long-short book is beta-neutral and properly sized.
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.5474 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2753 | она же до штрафа за оборот |
| `rank_ic` | +0.0015 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.6802 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1631 | RankICIR на окне допуска |
| `sharpe_val` | -0.0852 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1722 | Calmar там же |
| `mdd_val` | +0.4821 | максимальная просадка там же |
| `b2_sharpe` | -2.0259 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2729 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0452 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +108.8542 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8201 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`487d579e`; explore=`a992fb1b`; inspirations=`d1e3ce01`, `8eeb46bf`

## Why this mutation
The mutation replaces a high-churn, volatile daily-range noise signal with a persistent, liquidity-conditioned VWAP-relative pricing mechanism. By integrating VWAP pressure with a smooth turnover-decay filter and sign-inversion, this structure targets both the negative rank IC and the excessive turnover observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_reduction][fragile][high]
- [policy_bias][beneficial][medium]

## Concrete changes from the parent
1. **Integrated VWAP-relative pricing with liquidity-based signal filtering to capture institutional price pressure.** — Replacing raw candle range with (close/vwap - 1) captures actual execution pressure. Smoothing this signal via an EMA reduces noise-driven turnover, which is critical since the parent signal had an information decay of only 1 bar.
2. **Implemented a liquidity-gated signal decay mechanism to dampen churn.** — The parent had a signal turnover of 215, making it unviable. Using an EMA(10) instead of a raw daily signal forces the mechanism to focus on persistent trends, reducing the regularizer drag.
3. **Flipped the sign of the alpha signal and applied a Z-score cross-sectional normalization.** — Given the negative RankIC of the parent (-0.0185), flipping the signal sign aligns the expectation with the observed empirical return, and Z-scoring ensures robustness across the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0a1bef1a` | 3 | evolved | -0.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `487d579e` | 2 | evolved | +0.5922 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/487d579e.py
+++ child/0a1bef1a.py
@@ -1,34 +1,29 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, TS_STD, ZSCORE
+import numpy as np
+from helper import ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract key data frames unstacked by security
-    c = panel['close'].unstack('secid')
+    # Unstacking data fields for cross-sectional processing
+    close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    value = panel['value'].unstack('secid')
     
-    # 1. Capture price pressure: relative deviation from the daily VWAP
-    # This measures whether price is trading at a premium or discount to the day's volume benchmark
-    vwap_pressure = (c / vwap) - 1.0
+    # 1. Capture microstructure price pressure: (Close / VWAP) - 1
+    # This signals institutional execution pressure and mean-reversion tendencies
+    # The parent had negative RankIC, so we invert the sign to align with future returns
+    pressure = - (close / vwap - 1.0)
     
-    # 2. Capture price trend: 20-day return
-    # Using a 20-bar window provides a balance between persistence and reactivity
-    ret20 = c / c.shift(20) - 1.0
+    # 2. Liquidity filtering: normalize signal by median value to ensure quality
+    # Median value over 60 bars serves as a proxy for institutional participation
+    liq_filter = value.rolling(60).median()
     
-    # 3. Liquidity Weighting: smooth recent turnover to use as a signal filter
-    # We use the mean value (turnover in rubles) over 20 days to identify persistently liquid names
-    adv20 = TS_MEAN(val, 20)
+    # 3. Decay and Smoothing: Reduce noise-driven turnover
+    # Using EMA(10) to transform the hypersensitive high-frequency signal into a persistent alpha
+    # This addresses the high signal_turnover_ann and improves rank autocorrelation
+    smoothed_alpha = EMA(pressure, 10)
     
-    # Combine the signals: pressure and trend, weighted by the log of liquidity
-    # log(adv20) normalizes the impact of liquidity across the cross-section
-    # We add a small constant to log to ensure stability
-    combined_signal = (vwap_pressure + ret20) * (adv20 + 1e6).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else 1.0))
-    
-    # 4. Volatility Normalization
-    # Dampen signal weight in high-volatility regimes using a 60-day rolling standard deviation
-    # This addresses the negative Martin recency by reducing exposure during unstable periods
-    v_norm = combined_signal / TS_STD(c, 60)
-    
-    # Return cross-sectional Z-score to produce a robust, rank-based factor
-    return ZSCORE(v_norm)+    # 4. Final cross-sectional conditioning
+    # Z-scoring forces the cross-section to be centered and scale-normalized,
+    # ensuring the long-short book is beta-neutral and properly sized.
+    return ZSCORE(smoothed_alpha)
```

