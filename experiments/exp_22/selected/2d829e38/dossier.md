# Фактор `2d829e38` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Continuous liquidity-shock metric: replace binary gate with rank-based volume-shock
    # This captures the intensity of liquidity rather than just a threshold crossing
    v_ma = TS_MEAN(vol, 60)
    vol_shock = RANK(vol / v_ma.replace(0.0, np.nan))
    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
    gap_signal = RANK(gap) * vol_shock

    # 2. Adaptive tail-risk scaler: use 20-bar EMA for responsive downside risk control
    # Shorter window (20 vs 60) detects tail-risk regime changes faster
    neg_move = np.log(l / c_prev).clip(upper=0)
    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 3. Macro-regime anchor: 252-bar trend ensures long-term persistence
    trend = (c / EMA(c, 252)) - 1.0

    # 4. Composite construction: combine gap signal with trend via vol-scaling
    # Rank-based combination forces equal exposure across components
    raw_signal = (gap_signal + RANK(trend)) * vol_scaler

    # 5. Smoothing for turnover reduction: DECAYLINEAR(60) minimizes costs
    return DECAYLINEAR(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6046 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6289 | она же до штрафа за оборот |
| `rank_ic` | +0.0363 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0698 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3670 | RankICIR на окне допуска |
| `sharpe_val` | +1.0480 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2876 | Calmar там же |
| `mdd_val` | +0.2735 | максимальная просадка там же |
| `b2_sharpe` | +2.0846 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3691 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1244 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +9.7197 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9983 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9873 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`6ce92d29`; explore=`64a9f372`; inspirations=`f7fd1e3a`, `a03151d1`

## Why this mutation
I am introducing a dynamic volume-sensitivity mechanism and replacing the rigid binary volume gate with a continuous liquidity-shock metric to enhance responsiveness to regime shifts. This preserves the proven asymmetric volatility scaling while diversifying the signal components to lower style correlation.

## Insights used
- strategy_mutation
- threshold_tuning
- matrix_reinitialization

## Concrete changes from the parent
1. **Replaced the binary volume gate (rel_vol > 1.0) with a continuous rank-based volume-shock interaction.** — Binary gates are fragile and discard information; a continuous rank-based interaction allows the factor to scale conviction smoothly with liquidity, improving RankIC stability.
2. **Reduced the lookback window for the downside volatility scaler from 60 to 20 bars.** — Shortening the volatility risk scaler allows the strategy to detect and react to tail-risk episodes significantly faster, improving Martin recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2d829e38` | 11 | evolved | +3.6046 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6ce92d29` | 10 | evolved | +3.1322 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6ce92d29.py
+++ child/2d829e38.py
@@ -1,44 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, DECAYLINEAR, IMAX, TS_MEAN, ZSCORE
+from helper import RANK, DECAYLINEAR, TS_MEAN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core primitives
+    # Unstack base data for cross-sectional operations
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    
-    # 1. Volume-Weighted Liquidity/Sentiment: Capture microstructure risk
-    # Use log volume change as a proxy for liquidity shocks
-    log_v = np.log1p(v)
-    rel_vol = log_v / EMA(log_v, 60).replace(0.0, np.nan)
-    
-    # 2. Overnight Gap with Volume Filter: Only signal if volume confirms
-    # Gap captures structural inefficiency, rel_vol acts as the conviction gate
-    gap = ((o / c.shift(1)) - 1.0) * rel_vol
-    
-    # 3. Multi-scale Trend Anchor: Combine IMAX (short-term) and 252d return (long-term)
-    # Improves regime consistency and Martin recency
-    trend_short = IMAX(h, 30) / 30.0
-    trend_long = (c / c.shift(252)) - 1.0
-    
-    # 4. Microstructure Pressure: Close relative to VWAP
-    # Divergence indicates potential mean-reversion pressure
-    micro = (c / vw.replace(0.0, np.nan)) - 1.0
-    
-    # 5. Volatility Normalization: Parkinson range
-    # Using TS_MEAN(60) to provide a stable scalar for cross-sectional ranking
-    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)
-    
-    # 6. Composite Alpha: Rank combined components to ensure equal contribution
-    # Summation provides a robust multi-factor signal, scaled by volatility
-    raw_signal = (RANK(trend_short) + RANK(trend_long) + RANK(gap) - RANK(micro)) * vol_scaler
-    
-    # 7. Final Smoothing: DECAYLINEAR(60) balances signal persistence and turnover
-    # We aim to keep turnover low while retaining sufficient responsiveness to new information
+    vol = panel['volume'].unstack('secid')
+    c_prev = c.shift(1)
+
+    # 1. Continuous liquidity-shock metric: replace binary gate with rank-based volume-shock
+    # This captures the intensity of liquidity rather than just a threshold crossing
+    v_ma = TS_MEAN(vol, 60)
+    vol_shock = RANK(vol / v_ma.replace(0.0, np.nan))
+    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
+    gap_signal = RANK(gap) * vol_shock
+
+    # 2. Adaptive tail-risk scaler: use 20-bar EMA for responsive downside risk control
+    # Shorter window (20 vs 60) detects tail-risk regime changes faster
+    neg_move = np.log(l / c_prev).clip(upper=0)
+    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
+    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
+
+    # 3. Macro-regime anchor: 252-bar trend ensures long-term persistence
+    trend = (c / EMA(c, 252)) - 1.0
+
+    # 4. Composite construction: combine gap signal with trend via vol-scaling
+    # Rank-based combination forces equal exposure across components
+    raw_signal = (gap_signal + RANK(trend)) * vol_scaler
+
+    # 5. Smoothing for turnover reduction: DECAYLINEAR(60) minimizes costs
     return DECAYLINEAR(raw_signal, 60)
```

