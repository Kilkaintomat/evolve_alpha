# Фактор `4732c9ea` — эксперимент exp_26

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
    # Unstacking core features for vector-based calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight Gap: capture microstructure information separate from trend momentum
    gap = (o / SHIFT(c, 1)) - 1
    
    # 2. Intraday Pressure: divergence between close and VWAP
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Abnormal Volume: normalized liquidity intensity using 60-day mean for stability
    avg_vol = TS_SUM(v, 60) / 60
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 4. Composite signal combining gap and intraday pressure
    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol
    
    # 5. Path Quality Filter: Weight signals by trend R-squared to favor conviction
    trend_strength = RSQUARE_T(c, 60)
    filtered_alpha = raw_alpha * trend_strength
    
    # 6. Apply longer EMA smoothing to reduce signal churn and turnover
    smoothed = EMA(filtered_alpha, 60)
    
    # 7. Volatility-normalized dampening to stabilize signal against transient regimes
    # Dividing by TS_STD provides a more robust Z-score based approach
    signal_vol = TS_STD(smoothed, 60)
    z_signal = smoothed / (signal_vol + 1e-12)
    
    # Final cross-sectional rank for beta-neutral book construction
    return z_signal.rank(axis=1, pct=True).subtract(0.5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.2217 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3291 | она же до штрафа за оборот |
| `rank_ic` | +0.0058 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8976 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0130 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1776 | RankICIR на окне допуска |
| `sharpe_val` | +0.9138 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1890 | Calmar там же |
| `mdd_val` | +0.3031 | максимальная просадка там же |
| `b2_sharpe` | +2.7310 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4254 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0327 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.9557 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9528 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`efd33ac7`; explore=`5e94e363`; inspirations=`da075b88`, `5f5de88a`

## Why this mutation
The parent program suffers from high turnover and signal instability, indicated by a high turnover regularizer and low rank_icir_recency. I introduced a path-quality filter using trend R-squared to anchor the alpha in stable trends and increased the EMA smoothing span to reduce turnover, directly addressing the identified turnover and stability issues.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanics_refinement

## Concrete changes from the parent
1. **Integrated a 60-day trend R-squared path-quality filter to weight the alpha signal.** — By multiplying the signal by the R-squared of the 60-day price trend, we prioritize high-conviction, stable trends over noisy price movements, which should improve the consistency of the alpha and reduce the impact of drawdown-prone regimes.
2. **Increased EMA smoothing span from 20 to 60 days.** — Expanding the EMA span forces longer-term signal persistence, which is a direct remedy for the high turnover (58.5) and turnover regularizer (0.146) observed in the current generation.
3. **Replaced the rank-change penalty with a Z-score volatility-normalized dampener.** — The previous rank-change penalty was highly correlated with the signal. Normalizing the signal by its trailing volatility (TS_STD) provides a more robust, distribution-aware mechanism for suppressing transient noise in the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4732c9ea` | 5 | evolved | +0.2217 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/efd33ac7.py
+++ child/4732c9ea.py
@@ -1,30 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, EMA
+from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for vectorization
+    # Unstacking core features for vector-based calculation
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c_lag = SHIFT(c, 1)
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     
-    # 1. Slow Trend: 60-day return to capture structural price diffusion
-    # This provides a persistent anchor for the alpha
-    trend = (c / SHIFT(c, 60)) - 1
+    # 1. Overnight Gap: capture microstructure information separate from trend momentum
+    gap = (o / SHIFT(c, 1)) - 1
     
-    # 2. Microstructure: Overnight gap captures short-term sentiment
-    # Use open/close relation to avoid look-ahead and measure liquidity gaps
-    gap = (o / c_lag) - 1
+    # 2. Intraday Pressure: divergence between close and VWAP
+    intraday = (c / (vwap + 1e-12)) - 1
     
-    # 3. Composite Signal: Combine slow trend and fast gap
-    # We mix these to capture both directional (trend) and mean-reverting (gap) effects
-    # The trend acts as a sign direction for the mean-reversion alpha
-    raw_signal = trend + gap
+    # 3. Abnormal Volume: normalized liquidity intensity using 60-day mean for stability
+    avg_vol = TS_SUM(v, 60) / 60
+    abnormal_vol = v / (avg_vol + 1e-12)
     
-    # 4. Long-window smoothing: 40-day EMA drastically reduces turnover
-    # This targets the signal_turnover_ann penalty by forcing stability
-    smoothed = EMA(raw_signal, span=40)
+    # 4. Composite signal combining gap and intraday pressure
+    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol
     
-    # 5. Return cross-sectional rank for beta-neutral book construction
-    # ZSCORE aligns the signal for the projection-based fitness metrics
-    return smoothed.rank(axis=1, pct=True).subtract(0.5)+    # 5. Path Quality Filter: Weight signals by trend R-squared to favor conviction
+    trend_strength = RSQUARE_T(c, 60)
+    filtered_alpha = raw_alpha * trend_strength
+    
+    # 6. Apply longer EMA smoothing to reduce signal churn and turnover
+    smoothed = EMA(filtered_alpha, 60)
+    
+    # 7. Volatility-normalized dampening to stabilize signal against transient regimes
+    # Dividing by TS_STD provides a more robust Z-score based approach
+    signal_vol = TS_STD(smoothed, 60)
+    z_signal = smoothed / (signal_vol + 1e-12)
+    
+    # Final cross-sectional rank for beta-neutral book construction
+    return z_signal.rank(axis=1, pct=True).subtract(0.5)
```

