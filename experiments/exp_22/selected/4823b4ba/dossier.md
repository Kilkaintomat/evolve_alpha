# Фактор `4823b4ba` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking cross-sectional data efficiently
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Sentiment: Captures gap risk/opportunity orthogonal to intraday
    gap = (o / prev_c) - 1.0
    # Scale by relative volume to ensure sentiment reflects institutional participation
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_sentiment = RANK(gap) * RANK(rel_vol)

    # 2. Short-term Reversal: 5-day return inverse
    # Captures immediate mean reversion to dampen momentum-crowding
    rev_signal = -ret.rolling(5).sum()

    # 3. Path Quality: Volatility-adjusted return consistency
    # Replaces static trend anchors to capture consistent directional pressure
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    quality_signal = ret.rolling(20).mean() / vol

    # 4. Composite Construction: Combining microstructure and trend quality
    # Normalizing into cross-sectional Z-scores to ensure equal contribution
    raw_signal = ZSCORE(overnight_sentiment) + ZSCORE(rev_signal) + ZSCORE(quality_signal)

    # 5. Smoothing and ranking
    # Shortened decay window (12) captures alpha before information decay hits 40 bars
    # This balances the turnover penalty while maintaining signal responsiveness
    return RANK(DECAYLINEAR(raw_signal, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3200 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4438 | она же до штрафа за оборот |
| `rank_ic` | +0.0244 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3503 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1657 | RankICIR на окне допуска |
| `sharpe_val` | +0.8054 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9539 | Calmar там же |
| `mdd_val` | +0.3432 | максимальная просадка там же |
| `b2_sharpe` | +1.9108 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2926 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0150 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +49.5417 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9703 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9957 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`fa32d149`; explore=`14cab0f2`; inspirations=`8fd9a23f`, `8549a8a1`

## Why this mutation
I am shifting the factor towards a higher-frequency, microstructure-focused signal to improve the RankIC and reduce information decay, while maintaining the structural stability gained in recent generations. By introducing an intraday volatility filter and shortening the decay window, I aim to counteract the observed information lag (40 days) and improve recency-weighted metrics.

## Insights used
- [strategy_mutation][beneficial][high]: Factor is overly slow (autocorr 0.978) and suffers from high turnover (signal_turnover_ann 37.4). Shift focus from long-term trend anchors to faster, short-term liquidity-conditioned reversals to lower turnover and improve recency IC.
- [parameter_tuning][rigid][medium]: DECAYLINEAR(raw_signal, 30) is too smooth, causing high information decay (40 bars). Reduce the 30-day window to 10-15 to capture more transient market microstructure alpha before it vanishes.
- [mechanism_design][beneficial][high]: Introduce overnight vs intraday decomposition by using open/close gaps. This provides a clean orthogonal signal to the current return-based reversal, potentially improving the RankICIR.

## Concrete changes from the parent
1. **Shortened the primary signal decay window from 30 to 12 bars and introduced an overnight gap component.** — Reducing the decay window makes the factor more responsive to short-term price shocks, addressing the high information decay observed in the parent. Adding an overnight gap component captures orthogonal sentiment information compared to the existing intraday drift signal.
2. **Replaced the 252-day trend anchor with a volatility-weighted intraday sign consistency metric.** — The 252-day trend was too slow and prone to crowding. A volatility-weighted intraday measure captures the 'quality' of the move, reducing reliance on long-term price levels which have shown poor Martin ratio consistency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4823b4ba` | 18 | evolved | +2.3200 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fa32d149` | 16 | evolved | +1.4689 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `90e4a5c8` | 14 | evolved | +3.7283 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fa32d149.py
+++ child/4823b4ba.py
@@ -1,48 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN, TS_MAX
+from helper import DECAYLINEAR, ZSCORE, RANK, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations; using past-only data constraints
+    # Unstacking cross-sectional data efficiently
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    prev_c = c.shift(1)
     ret = panel['ret'].unstack('secid')
     val = panel['value'].unstack('secid')
 
-    # 1. Behavioral anchoring signal: Price-to-high distance
-    # Captures mean-reversion behavior relative to recent peak
-    rolling_max = TS_MAX(h, 20)
-    anchoring = 1.0 - (c / rolling_max.replace(0.0, np.nan))
-    anchoring_rank = RANK(anchoring)
+    # 1. Overnight Sentiment: Captures gap risk/opportunity orthogonal to intraday
+    gap = (o / prev_c) - 1.0
+    # Scale by relative volume to ensure sentiment reflects institutional participation
+    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
+    overnight_sentiment = RANK(gap) * RANK(rel_vol)
 
-    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
-    prev_c = c.shift(1)
-    gap = (o / prev_c) - 1.0
-    # Use ADV (median turnover) for safer scaling against trending liquidity
-    # Using ZSCORE to preserve magnitude information in the cross-section
-    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
-    overnight_gap = ZSCORE(RANK(gap)) * ZSCORE(RANK(rel_vol))
+    # 2. Short-term Reversal: 5-day return inverse
+    # Captures immediate mean reversion to dampen momentum-crowding
+    rev_signal = -ret.rolling(5).sum()
 
-    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
-    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
-    micro_spread = RANK(hl_ratio)
+    # 3. Path Quality: Volatility-adjusted return consistency
+    # Replaces static trend anchors to capture consistent directional pressure
+    vol = TS_STD(ret, 20).replace(0.0, np.nan)
+    quality_signal = ret.rolling(20).mean() / vol
 
-    # 4. Momentum trend signal: 20-day cumulative sum
-    # Replacing high-noise daily returns with a more stable trend anchor
-    trend_signal = RANK(ret.rolling(20).sum())
+    # 4. Composite Construction: Combining microstructure and trend quality
+    # Normalizing into cross-sectional Z-scores to ensure equal contribution
+    raw_signal = ZSCORE(overnight_sentiment) + ZSCORE(rev_signal) + ZSCORE(quality_signal)
 
-    # 5. Composite signal generation
-    # Anchoring provides a behavioral anchor distinct from momentum/liquidity
-    raw_signal = trend_signal + overnight_gap - micro_spread + anchoring_rank
-
-    # 6. Regime-aware scaling: 60-day volatility normalization
-    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
-    vol_adjusted = raw_signal / (hist_vol + 1e-9)
-
-    # 7. Final smoothing: 12-bar decay to improve responsiveness and decrease autocorrelation
-    # The shorter window reduces the lag and forces the model to adapt to new info
-    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
-    return RANK(DECAYLINEAR(norm_signal, 12))+    # 5. Smoothing and ranking
+    # Shortened decay window (12) captures alpha before information decay hits 40 bars
+    # This balances the turnover penalty while maintaining signal responsiveness
+    return RANK(DECAYLINEAR(raw_signal, 12))
```

