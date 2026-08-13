# Фактор `776b9f9d` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, TS_STD, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_lag = SHIFT(c, 1)
    
    # 1. Slow Trend: 60-day return to capture structural price diffusion
    trend = (c / SHIFT(c, 60)) - 1
    
    # 2. Volatility-normalized Microstructure: Overnight gap relative to recent volatility
    # This ensures that gaps are meaningful relative to the stock's own historical noise
    gap = (o / c_lag) - 1
    vol_norm = TS_STD(ret, 20)
    norm_gap = gap / (vol_norm + 1e-6)
    
    # 3. Liquidity-filtering: Median ruble volume trend
    # We use volume as a proxy for conviction; higher conviction trends are more persistent
    avg_val = TS_SUM(v, 20) / 20
    liquidity_filter = v / (avg_val + 1e-6)
    
    # 4. Composite Signal: Combine slow trend and robust gap
    # The liquidity filter suppresses alpha in low-volume, noisy regimes
    raw_signal = (trend + norm_gap) * liquidity_filter
    
    # 5. Long-window smoothing: 40-day EMA reduces signal churn
    # This maintains the low-turnover mechanism that keeps turnover_reg low
    smoothed = EMA(raw_signal, span=40)
    
    # 6. Cross-sectional rank normalization provides a stable input
    # for the projection-based beta-neutral book construction
    return smoothed.rank(axis=1, pct=True).subtract(0.5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4503 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5227 | она же до штрафа за оборот |
| `rank_ic` | +0.0185 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0411 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1388 | RankICIR на окне допуска |
| `sharpe_val` | +0.7551 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0480 | Calmar там же |
| `mdd_val` | +0.3086 | максимальная просадка там же |
| `b2_sharpe` | +2.2163 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4310 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0615 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.9830 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9793 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5e94e363`; explore=`efd33ac7`; inspirations=`da075b88`, `2238f0cc`

## Why this mutation
The parent factor is stable but lacks sensitivity and suffers from regime-unaware momentum. I introduced a volatility-normalized microstructure gap and a cross-sectional liquidity-conditioned filter to improve return consistency while maintaining the low-turnover profile that anchors the current fitness.

## Insights used
- [strategy_mutation][beneficial][medium]
- [policy_bias_optimization][fragile][high]
- [strategy_mutation][beneficial][low]

## Concrete changes from the parent
1. **Normalized the overnight gap by 20-day return volatility to improve cross-sectional comparability.** — Normalizing the gap by TS_STD prevents outlier price moves in volatile stocks from dominating the ranking, contributing to more consistent cross-sectional alpha.
2. **Added a volume-weighted liquidity filter using a 20-day average ruble turnover.** — Conditioning the trend magnitude on recent liquidity ensures that the momentum signal is robust and less likely to be fueled by liquidity-starved price spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `776b9f9d` | 5 | evolved | +1.4503 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5e94e363.py
+++ child/776b9f9d.py
@@ -1,36 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK
+from helper import SHIFT, EMA, TS_STD, TS_SUM
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core features
+    # Unstack data into wide format for vectorization
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-
-    # 1. Overnight Gap: capture microstructure information separate from trend momentum
-    gap = (o / SHIFT(c, 1)) - 1
+    v = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    c_lag = SHIFT(c, 1)
     
-    # 2. Intraday Pressure: divergence between close and VWAP
-    intraday = (c / (vwap + 1e-12)) - 1
+    # 1. Slow Trend: 60-day return to capture structural price diffusion
+    trend = (c / SHIFT(c, 60)) - 1
     
-    # 3. Abnormal Volume: normalized liquidity intensity
-    avg_vol = TS_SUM(v, 20) / 20
-    abnormal_vol = v / (avg_vol + 1e-12)
+    # 2. Volatility-normalized Microstructure: Overnight gap relative to recent volatility
+    # This ensures that gaps are meaningful relative to the stock's own historical noise
+    gap = (o / c_lag) - 1
+    vol_norm = TS_STD(ret, 20)
+    norm_gap = gap / (vol_norm + 1e-6)
     
-    # 4. Composite signal combining gap and intraday pressure
-    # We weight the gap higher as it contains distinct information
-    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol
+    # 3. Liquidity-filtering: Median ruble volume trend
+    # We use volume as a proxy for conviction; higher conviction trends are more persistent
+    avg_val = TS_SUM(v, 20) / 20
+    liquidity_filter = v / (avg_val + 1e-6)
     
-    # 5. Smoothing signal
-    smoothed = EMA(raw_alpha, 20)
+    # 4. Composite Signal: Combine slow trend and robust gap
+    # The liquidity filter suppresses alpha in low-volume, noisy regimes
+    raw_signal = (trend + norm_gap) * liquidity_filter
     
-    # 6. Rank-change penalty: reduce churn by dampening shifts in rank
-    # This forces stability in the final signal ranking
-    z_signal = ZSCORE(smoothed)
-    rank_signal = RANK(z_signal)
-    penalty = RANK(z_signal - SHIFT(z_signal, 1))
+    # 5. Long-window smoothing: 40-day EMA reduces signal churn
+    # This maintains the low-turnover mechanism that keeps turnover_reg low
+    smoothed = EMA(raw_signal, span=40)
     
-    # Final signal constrained by cross-sectional rank stability
-    return z_signal - 0.2 * penalty+    # 6. Cross-sectional rank normalization provides a stable input
+    # for the projection-based beta-neutral book construction
+    return smoothed.rank(axis=1, pct=True).subtract(0.5)
```

