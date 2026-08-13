# Фактор `c312846b` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Overnight Gap: microstructure information distinct from intraday
    gap = (o / SHIFT(c, 1)) - 1
    
    # 2. Intraday Pressure: close vs VWAP divergence
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Abnormal Volume: liquidity intensity normalization
    avg_vol = EMA(v, 20)
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 4. Composite signal with path-quality filter
    # Multiplying by R-squared filters for high-conviction trends
    trend_stability = RSQUARE_T(c, 60)
    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol * trend_stability
    
    # 5. Smoothing with longer span to reduce turnover penalty
    smoothed = EMA(raw_alpha, 40)
    z_signal = ZSCORE(smoothed)
    
    # 6. Rank-change penalty: stronger penalty (0.6) forces sign stability
    # Normalized by rolling volatility to ensure scaling consistency
    signal_diff = z_signal - SHIFT(z_signal, 1)
    penalty = RANK(signal_diff / (TS_STD(z_signal, 20) + 1e-12))
    
    # Return the penalized ranking for beta-neutral construction
    final_signal = z_signal - 0.6 * penalty
    return final_signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7869 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0047 | она же до штрафа за оборот |
| `rank_ic` | +0.0093 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6674 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1176 | RankICIR на окне допуска |
| `sharpe_val` | +0.3996 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5906 | Calmar там же |
| `mdd_val` | +0.3779 | максимальная просадка там же |
| `b2_sharpe` | +1.8760 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2975 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0057 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +87.1068 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8587 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`324bc5c7`; explore=`5e94e363`; inspirations=`efd33ac7`, `5c2d28f5`

## Why this mutation
I am combining the robust microstructure components (gap and intraday pressure) from the parent 2 with the path-quality stabilization and turnover reduction techniques suggested by insights. By integrating R-squared-weighted signal scaling and a stronger rank-penalty, I aim to improve the signal-to-noise ratio and reduce churn.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanics_refinement

## Concrete changes from the parent
1. **Integrated an R-squared trend-stability filter to scale the raw alpha signal.** — Multiplying alpha by price trend R-squared prioritizes stocks with high-conviction, stable trends, which reduces exposure to noisy, mean-reverting price movements that often degrade rank IC.
2. **Increased the rank-change churn penalty from 0.2 to 0.6.** — A higher penalty for rank changes forces the portfolio to maintain more consistent positions across time, directly reducing the turnover regularizer and improving the net-of-fee return.
3. **Replaced simple EMA with a longer span and added a volatility-normalization for the change penalty.** — Smoothing the signal over a longer span (40 days vs 20 days) improves signal persistence, while normalizing the churn penalty by TS_STD ensures that rank shifts are penalized relative to the volatility of the signal itself.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c312846b` | 5 | evolved | +0.7869 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/324bc5c7.py
+++ child/c312846b.py
@@ -1,13 +1,38 @@
-"""GTJA #174: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_STD
-from seed_pools.ops import SMA_CN
-
+from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return SMA_CN(TS_STD(c, 20).where(c > pc, 0.0), 20, 1)+    # Unstack data for cross-sectional processing
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+
+    # 1. Overnight Gap: microstructure information distinct from intraday
+    gap = (o / SHIFT(c, 1)) - 1
+    
+    # 2. Intraday Pressure: close vs VWAP divergence
+    intraday = (c / (vwap + 1e-12)) - 1
+    
+    # 3. Abnormal Volume: liquidity intensity normalization
+    avg_vol = EMA(v, 20)
+    abnormal_vol = v / (avg_vol + 1e-12)
+    
+    # 4. Composite signal with path-quality filter
+    # Multiplying by R-squared filters for high-conviction trends
+    trend_stability = RSQUARE_T(c, 60)
+    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol * trend_stability
+    
+    # 5. Smoothing with longer span to reduce turnover penalty
+    smoothed = EMA(raw_alpha, 40)
+    z_signal = ZSCORE(smoothed)
+    
+    # 6. Rank-change penalty: stronger penalty (0.6) forces sign stability
+    # Normalized by rolling volatility to ensure scaling consistency
+    signal_diff = z_signal - SHIFT(z_signal, 1)
+    penalty = RANK(signal_diff / (TS_STD(z_signal, 20) + 1e-12))
+    
+    # Return the penalized ranking for beta-neutral construction
+    final_signal = z_signal - 0.6 * penalty
+    return final_signal
```

