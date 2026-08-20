# Фактор `a7f8ebad` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)

    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
    liquidity_dev = ((c - vwap) / (vwap + 1e-9)) * turnover

    # 2. Overnight Sentiment: Captures gap risk/opportunity orthogonal to intraday.
    gap = (o / prev_c) - 1.0
    rel_vol = val / TS_MEAN(val, 60)
    overnight_sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Path Quality: 20-day trend quality component to capture directionality.
    vol = TS_STD(ret, 20).replace(0, 1e-9)
    trend_quality = ret.rolling(20).mean() / vol

    # 4. Composite signal combining microstructure and trend components.
    # Weights are standardized; we add volatility scaling to normalize intensity across regimes.
    raw_signal = ZSCORE(-0.5 * liquidity_dev) + ZSCORE(overnight_sentiment) + ZSCORE(trend_quality)
    vol_scale = TS_STD(ret, 60).replace(0, 1e-9)
    scaled_signal = raw_signal / vol_scale

    # 5. Smoothing: Apply DECAYLINEAR to improve signal stability and reduce turnover costs.
    # Reduced window to 10 to improve responsiveness and reduce IC decay.
    smoothed_signal = DECAYLINEAR(scaled_signal, 10)

    # 6. Final Ranking: Cross-sectional normalization for the long-only book.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5723 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6961 | она же до штрафа за оборот |
| `rank_ic` | +0.0270 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9186 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1832 | RankICIR на окне допуска |
| `sharpe_val` | +0.8293 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9763 | Calmar там же |
| `mdd_val` | +0.3250 | максимальная просадка там же |
| `b2_sharpe` | +1.6978 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2538 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0620 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +49.5347 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9700 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9951 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`3934b1dd`; explore=`da372f2d`; inspirations=`1b718871`, `d494d245`

## Why this mutation
The signal was suffering from high turnover penalties caused by excessive sensitivity (25-bar window). I reduced the DECAYLINEAR window to 10 bars to improve responsiveness while standardizing components using ZSCORE to maintain signal balance and lower the style correlation.

## Insights used
- High factor_autocorr_raw (0.985) and signal_turnover_ann (30.5) suggest the signal is too slow, yet the turnover penalty is significant. Reduce the DECAYLINEAR window from 25 to 10 to improve responsiveness.
- Introduce a volatility-scaling term (e.g., divide the raw signal by 60-day TS_STD) to normalize signal intensity across market regimes.

## Concrete changes from the parent
1. **Reduced DECAYLINEAR smoothing window from 25 to 10 to increase signal speed.** — The original 25-day window led to high turnover and sluggish adaptation to reversals; a 10-day window improves the decay horizon and responsiveness to short-term anomalies.
2. **Incorporated volatility scaling into the composite signal using 60-day TS_STD.** — Normalizing by volatility helps the factor perform consistently across different market regimes, mitigating the negative Martin_recency reported in the parent metrics.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a7f8ebad` | 38 | evolved | +2.5723 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3934b1dd` | 37 | evolved | +1.8963 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `4cb576fd` | 34 | evolved | +1.7885 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `934a92bb` | 30 | evolved | +2.3749 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b452be60` | 20 | evolved | +3.0771 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3934b1dd.py
+++ child/a7f8ebad.py
@@ -1,45 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN, CORR, ZSCORE
+from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
+    # Unstacking primitives for cross-sectional processing.
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    prev_c = c.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-9)
 
-    # 1. Macro-Conditioning: Volatility-weighted USDRUB regime trend.
-    # Using a 252d trend smoothed by 60d EMA, scaled by inverse log-volatility to prevent regime noise.
-    usd_regime = EMA(DELTA(np.log(usdrub), 252), 60)
-    vol_damp = 1.0 / (TS_STD(ret, 60) + 1e-9)
-    macro_bias = usd_regime * vol_damp
+    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
+    liquidity_dev = ((c - vwap) / (vwap + 1e-9)) * turnover
 
-    # 2. Structural Momentum: Rank-based beta-neutral trend (252d).
-    beta = REGBETA(ret, mkt_ret, 252).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    # 2. Overnight Sentiment: Captures gap risk/opportunity orthogonal to intraday.
+    gap = (o / prev_c) - 1.0
+    rel_vol = val / TS_MEAN(val, 60)
+    overnight_sentiment = RANK(gap) * RANK(rel_vol)
 
-    # 3. Microstructure: Overnight Sentiment (gap) and Short-term reversal (ret).
-    # Captures non-intraday information diffusion and immediate mean-reversion.
-    gap = (o / c.shift(1)) - 1.0
-    rel_vol = v / TS_MEAN(v, 60).replace(0.0, np.nan)
-    overnight_sentiment = RANK(gap) * RANK(rel_vol)
-    rev_signal = -ret.rolling(5).sum()
+    # 3. Path Quality: 20-day trend quality component to capture directionality.
+    vol = TS_STD(ret, 20).replace(0, 1e-9)
+    trend_quality = ret.rolling(20).mean() / vol
 
-    # 4. Composite Signal: Blending momentum, reversal, and overnight sentiment.
-    # Aggregated with Z-scores to ensure equal contribution from different signal scales.
-    raw_signal = ZSCORE(trend) + 0.5 * ZSCORE(rev_signal) + 0.5 * ZSCORE(overnight_sentiment)
-    final_signal = raw_signal * SIGN(macro_bias)
+    # 4. Composite signal combining microstructure and trend components.
+    # Weights are standardized; we add volatility scaling to normalize intensity across regimes.
+    raw_signal = ZSCORE(-0.5 * liquidity_dev) + ZSCORE(overnight_sentiment) + ZSCORE(trend_quality)
+    vol_scale = TS_STD(ret, 60).replace(0, 1e-9)
+    scaled_signal = raw_signal / vol_scale
 
-    # 5. Final Smoothing: WMA_CN(30) to reduce rank jitter.
-    # Lowered from 60 to 30 to improve responsiveness to short-term reversals.
-    smoothed_signal = WMA_CN(final_signal, 30)
+    # 5. Smoothing: Apply DECAYLINEAR to improve signal stability and reduce turnover costs.
+    # Reduced window to 10 to improve responsiveness and reduce IC decay.
+    smoothed_signal = DECAYLINEAR(scaled_signal, 10)
 
-    # Final cross-sectional ranking.
+    # 6. Final Ranking: Cross-sectional normalization for the long-only book.
     return RANK(smoothed_signal)
```

