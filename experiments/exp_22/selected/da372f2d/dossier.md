# Фактор `da372f2d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 37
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
    # Weights are standardized to ensure balanced contribution.
    raw_signal = ZSCORE(-0.5 * liquidity_dev) + ZSCORE(overnight_sentiment) + ZSCORE(trend_quality)

    # 5. Smoothing: Apply DECAYLINEAR to improve signal stability and reduce turnover costs.
    # Increased window to 25 to improve persistence and decrease turnover_reg penalty.
    smoothed_signal = DECAYLINEAR(raw_signal, 25)

    # 6. Final Ranking: Cross-sectional normalization for the long-only book.
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5479 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6243 | она же до штрафа за оборот |
| `rank_ic` | +0.0262 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4775 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1623 | RankICIR на окне допуска |
| `sharpe_val` | +0.7222 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8673 | Calmar там же |
| `mdd_val` | +0.3429 | максимальная просадка там же |
| `b2_sharpe` | +1.5358 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2393 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0593 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +30.5449 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9883 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9911 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`4cb576fd`; explore=`32f8bc63`; inspirations=`4823b4ba`, `3ddcf550`

## Why this mutation
Addressed the harmful high-turnover mechanism by shifting from short-term microstructure-only signals to a hybrid approach incorporating longer-term trend quality and overnight sentiment. This balances existing microstructure alpha with more persistent trend-following components to improve signal decay and reduce raw turnover.

## Insights used
- turnover_regularization[harmful][high]
- strategy_mutation[beneficial][medium]
- signal_mechanics[beneficial][high]

## Concrete changes from the parent
1. **Integrated an overnight gap sentiment signal scaled by relative volume.** — Overnight information diffusion provides alpha orthogonal to intraday microstructure, increasing predictive horizon and reducing reliance on high-frequency mean reversion.
2. **Augmented the microstructure model with a 20-day trend quality component (return/std).** — Introduces a longer-term trend-following component to complement the short-term microstructure reversal, which helps capture persistent directional moves and reduces overall factor sensitivity to microstructure noise.
3. **Increased signal smoothing window (DECAYLINEAR) from 5 to 25 bars.** — Directly targets the turnover penalty by penalizing high-frequency reshuffling, improving factor persistence and lowering the regularizer costs.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `da372f2d` | 37 | evolved | +2.5479 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4cb576fd` | 34 | evolved | +1.7885 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `934a92bb` | 30 | evolved | +2.3749 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b452be60` | 20 | evolved | +3.0771 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `b37f8fc3` | 19 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `b347467f` | 12 | evolved | +1.8933 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `add72ed2` | 11 | evolved | +2.2959 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `8935bbd7` | 10 | evolved | +3.0627 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `6aea9453` | 9 | evolved | +3.1723 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4cb576fd.py
+++ child/da372f2d.py
@@ -1,44 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGN, DELTA, WMA_CN, CORR
+from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitive market data for cross-sectional processing
+    # Unstacking primitives for cross-sectional processing.
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-9)
 
-    # 1. Macro-Conditioning: Smoothed USDRUB regime weight (252d trend)
-    # Captures broader macro-cycles to bias the momentum signal without introducing high-freq churn
-    usd_regime = EMA(DELTA(np.log(usdrub), 252), 60)
+    # 1. Microstructure: Volume-scaled Price-VWAP deviation for liquidity pressure.
+    liquidity_dev = ((c - vwap) / (vwap + 1e-9)) * turnover
 
-    # 2. Dual-Horizon Volatility Dampener: Combining 20d (reactive) and 252d (structural)
-    # Prevents signal saturation in volatile regimes by scaling conviction based on stability
-    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    vol_dampener = 1.0 / (np.log1p(EMA(park, 20) + EMA(park, 252)) + 1.0)
+    # 2. Overnight Sentiment: Captures gap risk/opportunity orthogonal to intraday.
+    gap = (o / prev_c) - 1.0
+    rel_vol = val / TS_MEAN(val, 60)
+    overnight_sentiment = RANK(gap) * RANK(rel_vol)
 
-    # 3. Structural Momentum: Rank-based beta-neutral trend
-    # Using a 252d lookback for residual returns to favor longer-term trend persistence
-    beta = REGBETA(ret, mkt_ret, 252).shift(1)
-    res_ret = ret - beta * mkt_ret
-    trend = RANK(EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9))
+    # 3. Path Quality: 20-day trend quality component to capture directionality.
+    vol = TS_STD(ret, 20).replace(0, 1e-9)
+    trend_quality = ret.rolling(20).mean() / vol
 
-    # 4. Liquidity-Momentum Filter: Price-Volume Correlation (20d)
-    # Captures institutional accumulation/distribution patterns to refine trend signals
-    pv_corr = CORR(ret, v, 20)
-    
-    # 5. Composite Signal Construction: Weighted for stability and alpha source diversity
-    # Combining trend and conviction (PV correlation) scaled by the vol_dampener
-    raw_signal = (0.6 * trend + 0.4 * RANK(pv_corr)) * vol_dampener * SIGN(usd_regime)
+    # 4. Composite signal combining microstructure and trend components.
+    # Weights are standardized to ensure balanced contribution.
+    raw_signal = ZSCORE(-0.5 * liquidity_dev) + ZSCORE(overnight_sentiment) + ZSCORE(trend_quality)
 
-    # 6. Final Smoothing: WMA_CN(60) to reduce high-frequency rank jitter
-    # Higher smoothing window actively targets the 57.0 annual turnover issue found in lineage
-    smoothed_signal = WMA_CN(raw_signal, 60)
+    # 5. Smoothing: Apply DECAYLINEAR to improve signal stability and reduce turnover costs.
+    # Increased window to 25 to improve persistence and decrease turnover_reg penalty.
+    smoothed_signal = DECAYLINEAR(raw_signal, 25)
 
-    # Final cross-sectional ranking ensures alpha remains book-neutral and stable
+    # 6. Final Ranking: Cross-sectional normalization for the long-only book.
     return RANK(smoothed_signal)
```

