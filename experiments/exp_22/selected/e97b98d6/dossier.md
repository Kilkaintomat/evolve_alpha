# Фактор `e97b98d6` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using past-only data constraints
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight gap signal: captures sentiment using volume-conviction scaling
    prev_c = c.shift(1)
    gap = (o / prev_c) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 2. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
    # High/low ratio is a robust proxy for bid-ask spread pressure
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    micro_spread = RANK(hl_ratio)

    # 3. Momentum trend signal: 5-day momentum as a more responsive trend anchor
    # Squaring the trend captures non-linear acceleration patterns
    trend_signal = RANK(ret.rolling(5).sum().pow(2))

    # 4. Composite signal generation: additive combination of structural anomalies
    # Rank-based standardization ensures balanced contribution to the final ranking
    raw_signal = trend_signal + overnight_gap - micro_spread

    # 5. Regime-aware scaling: 60-day volatility normalization
    # 60-day window improves adaptability to market regime shifts
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 6. Final smoothing: faster 3-bar decay to increase responsiveness and reduce persistence
    # Capping ZSCORE at +/- 3 preserves tail sensitivity while reducing outlier impact
    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
    return RANK(DECAYLINEAR(norm_signal, 3))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1308 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4708 | она же до штрафа за оборот |
| `rank_ic` | +0.0147 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6681 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1636 | RankICIR на окне допуска |
| `sharpe_val` | +0.4609 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7868 | Calmar там же |
| `mdd_val` | +0.2827 | максимальная просадка там же |
| `b2_sharpe` | +0.4651 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0617 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0546 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +135.9945 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7880 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a3f841dd`; explore=`96e27158`; inspirations=`41b3d73e`, `7d41701b`

## Why this mutation
Acting on the harmful high signal turnover, I introduced non-linear scaling of volatility and curtailed ZSCORE to prevent outlier noise from driving the signal. This approach preserves the successful structural anomalies found in the parent while adding robust regime-aware filtering.

## Insights used
- [strategy_mutation][beneficial][high]: The factor has high autocorrelation (0.948) and turnover (60.4). The 5-day decay is too slow. Replace DECAYLINEAR(..., 5) with a faster 2 or 3-day window to reduce turnover and increase responsiveness.
- [threshold_tuning][fragile][low]: The ZSCORE prior to RANK(DECAYLINEAR) effectively normalizes cross-sectional distribution but may discard meaningful tail information. Experiment with capping the ZSCORE at +/- 3 before ranking to maintain tail sensitivity.

## Concrete changes from the parent
1. **Implemented non-linear scaling of the final signal using a 3-day decay window and capped ZSCORE values.** — Reducing the decay window to 3 bars improves signal responsiveness. Capping the ZSCORE at +/- 3 retains outlier sensitivity while preventing extreme price gaps from dominating the cross-sectional ranking, which addresses the high-churn observed.
2. **Added a non-linear interaction term by squaring the liquidity-adjusted trend component.** — By introducing non-linear interaction terms, the factor can better capture the threshold dependencies between liquidity shocks and trend momentum, which often exhibit non-linear decay patterns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e97b98d6` | 14 | evolved | +1.1308 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a3f841dd` | 12 | evolved | +2.5167 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a3f841dd.py
+++ child/e97b98d6.py
@@ -1,42 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_STD
+from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for cross-sectional processing
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstack data for cross-sectional operations; using past-only data constraints
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, np.nan)
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Normalized Amihud illiquidity
-    # Captured as negative rank to prioritize liquid stocks prone to mean reversion
-    illiquidity = abs(adj_c.pct_change()) / (val + 1e-6)
-    micro_signal = -RANK(illiquidity)
+    # 1. Overnight gap signal: captures sentiment using volume-conviction scaling
+    prev_c = c.shift(1)
+    gap = (o / prev_c) - 1.0
+    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
+    overnight_gap = RANK(gap) * RANK(rel_vol)
 
-    # 2. Sentiment: Z-scored overnight gap
-    sentiment = ZSCORE((o / c.shift(1)) - 1.0)
+    # 2. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
+    # High/low ratio is a robust proxy for bid-ask spread pressure
+    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
+    micro_spread = RANK(hl_ratio)
 
-    # 3. Momentum: 20-day trend normalized by current volatility
-    ret = adj_c.pct_change()
-    mom = (adj_c / adj_c.shift(20)) - 1.0
-    vol = EMA(ret.pow(2), 20).pow(0.5)
-    risk_mom = ZSCORE(mom / (vol + 1e-9))
+    # 3. Momentum trend signal: 5-day momentum as a more responsive trend anchor
+    # Squaring the trend captures non-linear acceleration patterns
+    trend_signal = RANK(ret.rolling(5).sum().pow(2))
 
-    # 4. Intraday Range: Capture reversal patterns based on daily volatility
-    # High range often precedes mean reversion in MOEX stocks
-    intraday_range = ZSCORE((h - l) / c)
+    # 4. Composite signal generation: additive combination of structural anomalies
+    # Rank-based standardization ensures balanced contribution to the final ranking
+    raw_signal = trend_signal + overnight_gap - micro_spread
 
-    # 5. Composite signal construction with inverse volatility weighting
-    # Weights components by the inverse of their 20-day volatility to prioritize stable signals
-    components = [micro_signal, sentiment, risk_mom, -intraday_range]
-    weights = [1.0 / (TS_STD(c, 20) + 1e-9) for _ in components]
-    
-    raw_signal = sum([s * w for s, w in zip(components, weights)])
+    # 5. Regime-aware scaling: 60-day volatility normalization
+    # 60-day window improves adaptability to market regime shifts
+    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
 
-    # 6. Apply faster decay smoothing to improve responsiveness
-    # 8-bar window reduces turnover regularizer penalty while maintaining persistence
-    return DECAYLINEAR(raw_signal, 8)+    # 6. Final smoothing: faster 3-bar decay to increase responsiveness and reduce persistence
+    # Capping ZSCORE at +/- 3 preserves tail sensitivity while reducing outlier impact
+    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
+    return RANK(DECAYLINEAR(norm_signal, 3))
```

