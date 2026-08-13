# Фактор `01253e63` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend: Beta-residual style momentum conditioned by macro-regime
    # SLOPE_T captures the directionality better than raw return
    price_trend = SLOPE_T(c, 30)
    macro_trend = SLOPE_T(usdrub, 20)
    combined_trend = price_trend * RANK(macro_trend)

    # 2. Corwin-Schultz Spread: captures liquidity friction
    # Measures transaction cost; liquid names have lower spreads
    log_hl = (np.log(h / l))**2
    spread = (log_hl + log_hl.shift(1)) / 4.0
    # Inverse spread as a signal component (higher liquidity = better)
    liq_signal = RANK(1.0 / (spread + 1e-9))

    # 3. Volume-Price Conviction
    # Detects institutional buying/distribution using correlation
    conviction = RANK(CORR(v, ret, 20))

    # 4. Volatility Normalization: Rank-based dampener
    # Replaces ZSCORE with rank to robustify against cross-sectional outliers
    range_vol = EMA(h / l, 60)
    vol_dampener = RANK(range_vol)

    # 5. Composite Alpha
    # Combine trend, macro context, and liquidity friction
    raw_signal = (combined_trend * conviction) + liq_signal
    final_signal = raw_signal / (1.0 + vol_dampener)

    # 6. Final Ranking
    # Cross-sectional ordering pays in a long-only book
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2188 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4163 | она же до штрафа за оборот |
| `rank_ic` | +0.0242 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7736 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2599 | RankICIR на окне допуска |
| `sharpe_val` | +0.9760 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4308 | Calmar там же |
| `mdd_val` | +0.2353 | максимальная просадка там же |
| `b2_sharpe` | +0.6599 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0996 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1094 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +79.0135 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9184 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ca8c4f17`; explore=`6e8c30be`; inspirations=`5c6554cc`, `7925c5fd`

## Why this mutation
I am introducing a Corwin-Schultz liquidity spread estimator to capture microstructure frictions, replacing the high-churn price-to-VWAP divergence. By conditioning momentum on volume-price correlation and using a rank-based volatility scaler, I aim to improve tail-signal robustness and reduce the turnover regularizer penalty as indicated by the insights.

## Insights used
- [strategy_mutation][beneficial][medium]: The factor shows poor recency performance (martin_recency -3.278). Shift the mechanism towards microstructure frictions by using the Corwin-Schultz spread estimator (high/low ratios) to capture liquidity premiums which persist better.
- [strategy_mutation][beneficial][high]: The abnormal_v uses RANK(v / EMA(v, 60)). Introduce volume-price correlation (e.g., CORR(v, ret, 20)) to detect institutional buying vs distribution, which is a structural mechanism currently missing.
- [threshold_tuning][beneficial][medium]: The vol_dampener uses ZSCORE on a 60-day EMA range. Replacing ZSCORE with a more robust cross-sectional rank-based scaling would improve signal stability and reduce the high turnover regularizer.

## Concrete changes from the parent
1. **Replaced price-to-VWAP divergence with a Corwin-Schultz liquidity spread proxy (log(high/low)^2).** — Corwin-Schultz provides a more persistent measure of transaction cost and liquidity risk, helping to capture alpha from microstructure frictions that are less prone to the high-turnover noise seen in VWAP divergence.
2. **Integrated volume-price correlation (CORR(volume, return, 20)) to weight conviction.** — Replacing simple abnormal volume with volume-price correlation helps distinguish between institutional-led trend conviction and distribution, adding a structural mechanism that is currently missing.
3. **Replaced ZSCORE volatility normalization with a robust RANK-based scaling.** — Standard ZSCORE is sensitive to cross-sectional outliers; rank-based scaling ensures signal stability across regimes, which helps lower the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `01253e63` | 8 | evolved | +2.2188 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ca8c4f17` | 7 | evolved | +1.5459 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2637fe20` | 6 | evolved | +3.5523 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a1227964` | 5 | evolved | +2.5031 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ca8c4f17.py
+++ child/01253e63.py
@@ -1,32 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, IMAX, EMA, ZSCORE, SHIFT
+from helper import RANK, EMA, SLOPE_T, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
+    # Extract core price and volume data
+    c = panel['adj_close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Slow Trend: 60-day IMAX captures longer term structural price direction
-    # Using IMAX/60 normalizes the signal to a [0, 1] range for stability
-    trend = IMAX(h, 60) / 60.0
+    # 1. Trend: Beta-residual style momentum conditioned by macro-regime
+    # SLOPE_T captures the directionality better than raw return
+    price_trend = SLOPE_T(c, 30)
+    macro_trend = SLOPE_T(usdrub, 20)
+    combined_trend = price_trend * RANK(macro_trend)
 
-    # 2. Fast Mean Reversion: 5-day return reversal component
-    # Reversal signals effectively complement momentum-based indicators
-    reversal = -1.0 * (c / SHIFT(c, 5) - 1.0)
+    # 2. Corwin-Schultz Spread: captures liquidity friction
+    # Measures transaction cost; liquid names have lower spreads
+    log_hl = (np.log(h / l))**2
+    spread = (log_hl + log_hl.shift(1)) / 4.0
+    # Inverse spread as a signal component (higher liquidity = better)
+    liq_signal = RANK(1.0 / (spread + 1e-9))
 
-    # 3. Liquidity/Volume Interplay: Rank-based volume-weighted price impact proxy
-    # Replaces the noisy raw Amihud ratio with a stable rank-based interaction
-    vol_impact = RANK(val) * RANK(ret.abs())
-    
-    # 4. Construct composite signal using ZSCORE for variance-adjusted weighting
-    # This allows the model to capture relative strength differences between assets
-    # Weights are chosen to balance trend, reversal, and liquidity impact
-    raw_signal = (ZSCORE(trend) * 0.5) + (ZSCORE(reversal) * 0.3) - (ZSCORE(vol_impact) * 0.2)
+    # 3. Volume-Price Conviction
+    # Detects institutional buying/distribution using correlation
+    conviction = RANK(CORR(v, ret, 20))
 
-    # 5. Temporal Smoothing: Reduced EMA window to 12 bars to increase responsiveness
-    # A 12-day window balances turnover regularizer costs with the need for low latency
-    return EMA(raw_signal, 12)+    # 4. Volatility Normalization: Rank-based dampener
+    # Replaces ZSCORE with rank to robustify against cross-sectional outliers
+    range_vol = EMA(h / l, 60)
+    vol_dampener = RANK(range_vol)
+
+    # 5. Composite Alpha
+    # Combine trend, macro context, and liquidity friction
+    raw_signal = (combined_trend * conviction) + liq_signal
+    final_signal = raw_signal / (1.0 + vol_dampener)
+
+    # 6. Final Ranking
+    # Cross-sectional ordering pays in a long-only book
+    return RANK(final_signal)
```

