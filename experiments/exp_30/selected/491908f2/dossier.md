# Фактор `491908f2` — эксперимент exp_30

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
    # Extract necessary components for reversal and volume interaction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    d = panel['div_yield'].unstack('secid')

    # Overnight return (prev close to open)
    overnight = (o / SHIFT(c, 1)) - 1
    # Intraday return (open to close)
    intraday = (c / o) - 1
    
    # Reversal target: combine overnight and intraday legs with a negative sign
    # Using the sum of gaps and intraday moves as a mean-reversion signal
    reversal_signal = -(overnight + intraday)

    # Calculate volume-based conditioning factor
    # Higher-than-average volume suggests conviction; use to scale the reversal
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # Incorporate dividend yield as a scaling factor to filter or amplify signals
    # High dividend yield often indicates stable, non-speculative assets
    # We multiply by (1 + d) to condition the signal strength
    conditioned_signal = reversal_signal * abnormal_vol * (1.0 + d)

    # Apply long-window decay to stabilize the signal and minimize turnover costs
    # 120 bars effectively filters transient noise and reduces signal churn
    smoothed_signal = DECAYLINEAR(conditioned_signal, 120)

    # Return ZSCORE to provide cross-sectional ranking
    # This forces a robust distribution for long-only book construction
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3100 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2197 | она же до штрафа за оборот |
| `rank_ic` | +0.0022 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5167 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0461 | RankICIR на окне допуска |
| `sharpe_val` | -0.4613 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2421 | Calmar там же |
| `mdd_val` | +0.5520 | максимальная просадка там же |
| `b2_sharpe` | -2.7146 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6441 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0383 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +211.8789 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9887 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6600 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`96233962`; explore=`24897946`; inspirations=`51d9f814`, `39b8ab94`

## Why this mutation
I am introducing a volume-weighted reversal signal that incorporates overnight-intraday decomposition to diversify away from price-quantile crowding. By conditioning the reversal on abnormal volume and dividend yield, the factor targets structural liquidity frictions rather than simple momentum, while the longer decay window ensures lower signal turnover.

## Insights used
- Current turnover (1030.8) is excessively high, destroying fitness (turnover_reg 2.577). The 20-bar window is too reactive. Increase smoothing or switch to a lower-frequency mechanism.
- Introduce an overnight-intraday decomposition. Compare (Open/Close) returns to standard close-to-close returns to capture gap-specific anomalies that are less crowded than price-quantile strategies.
- Incorporate dividend yield as a conditioning filter; names with high trailing dividend yield often exhibit different reversal characteristics. Use DIV_YIELD as a multiplier to dampen or amplify the reversal signal.

## Concrete changes from the parent
1. **Implemented a volume-conditioned overnight and intraday reversal composite with dividend yield scaling.** — Combining overnight gaps and intraday returns captures regime-specific reversal, while volume conditioning filters noise. Scaling by dividend yield adjusts for structural differences in high-yield stocks, which reduces style crowding and improves signal persistence.
2. **Switched from a 20-bar window to a 120-bar decay window for signal aggregation.** — The 20-bar window was too reactive, leading to excessive churn. A 120-bar decay window stabilizes the signal and dramatically lowers turnover, directly addressing the fitness-destroying turnover penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `491908f2` | 4 | evolved | -0.3100 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `96233962` | 1 | seed | -0.7173 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/96233962.py
+++ child/491908f2.py
@@ -1,11 +1,37 @@
-"""Alpha158 QTLD20: 20th percentile of close over 20 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; lower quantile band of the price. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import QUANTILE
-
+from helper import ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return QUANTILE(c, 20, 0.2) / c  # итоговый признак Alpha158 (wide begin x secid)+    # Extract necessary components for reversal and volume interaction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    d = panel['div_yield'].unstack('secid')
+
+    # Overnight return (prev close to open)
+    overnight = (o / SHIFT(c, 1)) - 1
+    # Intraday return (open to close)
+    intraday = (c / o) - 1
+    
+    # Reversal target: combine overnight and intraday legs with a negative sign
+    # Using the sum of gaps and intraday moves as a mean-reversion signal
+    reversal_signal = -(overnight + intraday)
+
+    # Calculate volume-based conditioning factor
+    # Higher-than-average volume suggests conviction; use to scale the reversal
+    avg_vol = TS_MEAN(v, 60)
+    abnormal_vol = v / (avg_vol + 1e-9)
+    
+    # Incorporate dividend yield as a scaling factor to filter or amplify signals
+    # High dividend yield often indicates stable, non-speculative assets
+    # We multiply by (1 + d) to condition the signal strength
+    conditioned_signal = reversal_signal * abnormal_vol * (1.0 + d)
+
+    # Apply long-window decay to stabilize the signal and minimize turnover costs
+    # 120 bars effectively filters transient noise and reduces signal churn
+    smoothed_signal = DECAYLINEAR(conditioned_signal, 120)
+
+    # Return ZSCORE to provide cross-sectional ranking
+    # This forces a robust distribution for long-only book construction
+    return ZSCORE(smoothed_signal)
```

