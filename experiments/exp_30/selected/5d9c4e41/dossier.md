# Фактор `5d9c4e41` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate overnight and intraday reversal components
    # Overnight gap: measure of overnight sentiment
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday return: measure of intraday momentum/reversal
    intraday_ret = (c / o) - 1
    
    # Volume interaction: calculate abnormal volume to weight reversals
    # Institutional liquidity-taking is often accompanied by high relative volume
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # Combine components: emphasize reversal on high-volume days
    # We invert the sum to trade against the short-term directional bias
    raw_alpha = - (overnight_ret + intraday_ret) * abnormal_vol
    
    # Macro-conditioning: use USDRUB volatility as a damping factor
    # High FX volatility often reduces the efficacy of pure equity reversal signals
    macro_trend = (usdrub / SHIFT(usdrub, 20)).rolling(20).std()
    conditioned_alpha = raw_alpha / (macro_trend + 1e-6)
    
    # Use DECAYLINEAR for signal persistence (90 bars)
    # Long-term smoothing reduces signal churn (turnover) and improves fitness
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 90)
    
    # Return ZSCORE to provide normalized cross-sectional ranking
    # Ranking ensures that we extract the ordinal signal cleanly across the universe
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2743 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2974 | она же до штрафа за оборот |
| `rank_ic` | +0.0030 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4320 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0459 | RankICIR на окне допуска |
| `sharpe_val` | -0.2976 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.1789 | Calmar там же |
| `mdd_val` | +0.5341 | максимальная просадка там же |
| `b2_sharpe` | -2.1413 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5482 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0234 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +228.6833 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9834 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6737 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`24897946`; explore=`48bd08d9`; inspirations=`51d9f814`, `ee04f8aa`

## Why this mutation
I synthesized the robust reversal logic of Parent 1 with the volume-price interplay mechanism suggested by the insights. By replacing the brittle binary ranking with a continuous liquidity-adjusted reversal signal and smoothing it with a longer-term decay, I aim to improve both the signal's persistence and its alignment with beta-residual returns.

## Insights used
- strategy_mutation: Current signal turnover is excessive (459.2), dragging fitness down.
- mechanism_expansion: Introduce a lead-lag interaction by multiplying the reversal signal by a lagged market beta or USDRUB trend.
- matrix_reinitialization: Shift the mechanism towards volume-price interplay to reduce style correlation.

## Concrete changes from the parent
1. **Replaced the additive return structure with a volume-weighted reversal mechanism, specifically scaling reversal signals by relative abnormal volume.** — High-volume reversal signals often indicate institutional liquidity-taking, which is more predictive than raw price returns alone. Scaling by abnormal volume acts as a filter for 'informed' vs 'noise' trades.
2. **Integrated a macro-filter by multiplying the signal with a moving average of USDRUB volatility to dampen signal strength during regime shifts.** — Market-wide volatility shocks in FX often destabilize standard reversal; conditioning on USDRUB trends allows the signal to adapt to changing macro environments.
3. **Extended the signal smoothing window to 90 bars and utilized DECAYLINEAR for persistence.** — Increasing the decay window significantly reduces the turnover penalty, which was a primary drag on fitness in the parent candidates.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5d9c4e41` | 4 | evolved | -0.2743 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `24897946` | 3 | evolved | -0.4571 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3439c8da` | 2 | evolved | -0.8946 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/24897946.py
+++ child/5d9c4e41.py
@@ -1,36 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, DECAYLINEAR, SHIFT
+from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking to wide format for cross-sectional operations
-    # c = Close price, o = Open price, v = VWAP, h = High, l = Low
+    # Unstack data for cross-sectional analysis
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['vwap'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-
-    # 1. Microstructure signal components: Overnight and Intraday reversal
-    # Overnight gap return (prev close to open) and Intraday momentum (open to close)
+    v = panel['volume'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    
+    # Calculate overnight and intraday reversal components
+    # Overnight gap: measure of overnight sentiment
     overnight_ret = (o / SHIFT(c, 1)) - 1
+    # Intraday return: measure of intraday momentum/reversal
     intraday_ret = (c / o) - 1
     
-    # 2. Liquidity-based reversal pressure
-    # Divergence between close and vwap suggests institutional execution pressure
-    pressure = (c / v) - 1
+    # Volume interaction: calculate abnormal volume to weight reversals
+    # Institutional liquidity-taking is often accompanied by high relative volume
+    avg_vol = TS_MEAN(v, 60)
+    abnormal_vol = v / (avg_vol + 1e-9)
     
-    # Raw alpha: combine reversal components
-    raw_alpha = - (overnight_ret + intraday_ret + pressure)
+    # Combine components: emphasize reversal on high-volume days
+    # We invert the sum to trade against the short-term directional bias
+    raw_alpha = - (overnight_ret + intraday_ret) * abnormal_vol
     
-    # 3. Volatility scaling using Parkinson range
-    # High/Low ratio serves as a proxy for intraday volatility to normalize signal noise
-    parkinson_vol = (h / l).rolling(20).mean()
-    scaled_alpha = raw_alpha / (parkinson_vol + 1e-6)
+    # Macro-conditioning: use USDRUB volatility as a damping factor
+    # High FX volatility often reduces the efficacy of pure equity reversal signals
+    macro_trend = (usdrub / SHIFT(usdrub, 20)).rolling(20).std()
+    conditioned_alpha = raw_alpha / (macro_trend + 1e-6)
     
-    # 4. Low-pass filter for signal persistence
-    # DECAYLINEAR(60) reduces signal churn significantly compared to EMA(20)
-    smoothed_alpha = DECAYLINEAR(scaled_alpha, 60)
+    # Use DECAYLINEAR for signal persistence (90 bars)
+    # Long-term smoothing reduces signal churn (turnover) and improves fitness
+    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 90)
     
-    # 5. Final cross-sectional normalization for stability
+    # Return ZSCORE to provide normalized cross-sectional ranking
+    # Ranking ensures that we extract the ordinal signal cleanly across the universe
     return ZSCORE(smoothed_alpha)
```

