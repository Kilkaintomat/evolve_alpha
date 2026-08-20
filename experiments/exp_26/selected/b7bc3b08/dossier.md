# Фактор `b7bc3b08` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_lag = SHIFT(c, 1)
    
    # Macro context: Brent oil trend provides a regime-sensitive anchor
    brent = panel['brent'].unstack('secid')
    brent_trend = (brent / SHIFT(brent, 20)) - 1
    
    # 1. Slow Trend: 60-day return to capture structural price diffusion
    trend = (c / SHIFT(c, 60)) - 1
    
    # 2. Volatility-normalized Microstructure: Overnight gap relative to Parkinson range
    # Parkinson range provides a proxy for intraday noise (volatility)
    parkinson_vol = (h / l).rolling(20).apply(lambda x: (x**2).mean()**0.5)
    gap = (o / c_lag) - 1
    norm_gap = gap / (parkinson_vol + 1e-6)
    
    # 3. Composite Signal: Combine trend, gap, and macro regime conditioning
    # Incorporating macro trend as a non-linear multiplier to the core signal
    raw_signal = (trend + norm_gap) * (1 + brent_trend)
    
    # 4. Smoothing: EMA window 40 reduces turnover cost
    # Balancing signal decay with turnover reduction
    smoothed = EMA(raw_signal, span=40)
    
    # 5. Return cross-sectional rank for beta-neutral book construction
    # Rank-normalization ensures a consistent signal for the projection engine
    return smoothed.rank(axis=1, pct=True).subtract(0.5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2936 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3183 | она же до штрафа за оборот |
| `rank_ic` | +0.0228 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9083 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1460 | RankICIR на окне допуска |
| `sharpe_val` | +0.7141 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0050 | Calmar там же |
| `mdd_val` | +0.3086 | максимальная просадка там же |
| `b2_sharpe` | +2.0048 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3829 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0810 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.8501 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9983 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5e94e363`; explore=`efd33ac7`; inspirations=`da075b88`, `c5487299`

## Why this mutation
The existing strategy relies on a rigid 60-day trend and overnight gap, which leads to high rank autocorrelation and style crowding. By introducing a volatility-normalized microstructure component and dynamic macro-regime conditioning (Brent oil trend), we add non-linearly to the momentum signal, aiming to improve the Martin ratio and reduce style correlation.

## Insights used
- The factor relies on a simple trend-gap summation (style_max_corr=0.771). The high rank_autocorr (0.998) indicates extreme stability; mutate by introducing non-linear interaction terms to reduce style correlation with simple momentum.
- The factor ignores overnight vs. intraday volatility. Incorporate the Parkinson range or high/low volatility metrics to penalize names with excessive intraday noise, improving the beta-neutral book's drawdown.
- The model lacks macro-regime conditioning. Integrate a beta to Brent oil or USDRUB changes to reflect the market-specific risk factors of the MOEX index.

## Concrete changes from the parent
1. **Integrated a macro-regime conditioning factor by scaling the core momentum signal with the 20-day trend of Brent oil prices.** — MOEX assets are highly sensitive to energy prices. Tying the alpha signal to the macro trend of Brent introduces regime-aware sensitivity, helping the model adapt to energy-led market phases.
2. **Added a volatility-normalized microstructure filter using the ratio of the overnight gap to the 20-day Parkinson range (High-Low volatility).** — This penalizes assets with high intraday noise relative to their overnight gap signal. Normalizing by the Parkinson range provides a more robust measure of 'clean' gap moves across different liquidity environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b7bc3b08` | 5 | evolved | +1.2936 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5e94e363.py
+++ child/b7bc3b08.py
@@ -1,36 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK
+from helper import SHIFT, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core features
+    # Unstacking core features for vectorization
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-
-    # 1. Overnight Gap: capture microstructure information separate from trend momentum
-    gap = (o / SHIFT(c, 1)) - 1
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c_lag = SHIFT(c, 1)
     
-    # 2. Intraday Pressure: divergence between close and VWAP
-    intraday = (c / (vwap + 1e-12)) - 1
+    # Macro context: Brent oil trend provides a regime-sensitive anchor
+    brent = panel['brent'].unstack('secid')
+    brent_trend = (brent / SHIFT(brent, 20)) - 1
     
-    # 3. Abnormal Volume: normalized liquidity intensity
-    avg_vol = TS_SUM(v, 20) / 20
-    abnormal_vol = v / (avg_vol + 1e-12)
+    # 1. Slow Trend: 60-day return to capture structural price diffusion
+    trend = (c / SHIFT(c, 60)) - 1
     
-    # 4. Composite signal combining gap and intraday pressure
-    # We weight the gap higher as it contains distinct information
-    raw_alpha = (gap * 0.6 + intraday * 0.4) * abnormal_vol
+    # 2. Volatility-normalized Microstructure: Overnight gap relative to Parkinson range
+    # Parkinson range provides a proxy for intraday noise (volatility)
+    parkinson_vol = (h / l).rolling(20).apply(lambda x: (x**2).mean()**0.5)
+    gap = (o / c_lag) - 1
+    norm_gap = gap / (parkinson_vol + 1e-6)
     
-    # 5. Smoothing signal
-    smoothed = EMA(raw_alpha, 20)
+    # 3. Composite Signal: Combine trend, gap, and macro regime conditioning
+    # Incorporating macro trend as a non-linear multiplier to the core signal
+    raw_signal = (trend + norm_gap) * (1 + brent_trend)
     
-    # 6. Rank-change penalty: reduce churn by dampening shifts in rank
-    # This forces stability in the final signal ranking
-    z_signal = ZSCORE(smoothed)
-    rank_signal = RANK(z_signal)
-    penalty = RANK(z_signal - SHIFT(z_signal, 1))
+    # 4. Smoothing: EMA window 40 reduces turnover cost
+    # Balancing signal decay with turnover reduction
+    smoothed = EMA(raw_signal, span=40)
     
-    # Final signal constrained by cross-sectional rank stability
-    return z_signal - 0.2 * penalty+    # 5. Return cross-sectional rank for beta-neutral book construction
+    # Rank-normalization ensures a consistent signal for the projection engine
+    return smoothed.rank(axis=1, pct=True).subtract(0.5)
```

