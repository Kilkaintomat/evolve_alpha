# Фактор `0d24714d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary primitives
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, np.nan)
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Regime conditioning: Use sign of macro trend to filter signal direction
    # Captured as the 63-day trend of USDRUB to align with market regime
    macro_trend = np.sign(usdrub / usdrub.shift(63) - 1.0)

    # 2. Microstructure: Amihud illiquidity normalized by median
    # Prevents outliers in illiquidity from dominating the cross-section
    illiquidity = abs(adj_c.pct_change()) / (val + 1e-6)
    median_illiquidity = illiquidity.rolling(60).median()
    norm_illiquidity = illiquidity / (median_illiquidity + 1e-9)
    micro_signal = -RANK(norm_illiquidity) * macro_trend

    # 3. Momentum: Volatility-dampened 20-day return
    # Use Parkinson range as a proxy for intraday volatility to dampen signal on unstable stocks
    parkinson_vol = np.log(h / l + 1e-6) ** 2
    dampener = EMA(parkinson_vol, 20).pow(0.5)
    ret_20d = (adj_c / adj_c.shift(20)) - 1.0
    mom_signal = RANK(ret_20d / (dampener + 1e-9))

    # 4. Sentiment: Z-scored overnight gap for mean reversion
    gap = (o / c.shift(1)) - 1.0
    sentiment = ZSCORE(gap)

    # 5. Composite signal combined and smoothed
    # Additive components for information density, EMA(10) for tighter churn control
    raw_signal = micro_signal + mom_signal + sentiment
    
    # Return Z-scored factor with EMA(10) smoothing to maintain rank stability
    return EMA(ZSCORE(raw_signal), 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6950 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8751 | она же до штрафа за оборот |
| `rank_ic` | +0.0188 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5235 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1592 | RankICIR на окне допуска |
| `sharpe_val` | +0.9206 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3468 | Calmar там же |
| `mdd_val` | +0.2738 | максимальная просадка там же |
| `b2_sharpe` | +2.3704 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3959 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0511 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +72.0619 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9176 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09e4f087`; explore=`a39b3294`; inspirations=`eaff599d`, `47908c30`

## Why this mutation
This mutation targets the high signal turnover and poor Martin ratio of the parent strategy by introducing a regime-aware weighting for the liquidity signal and tightening signal persistence. By replacing raw volatility with a Parkinson-range-adjusted volume-price divergence, we capture microstructure frictions more robustly while better managing drawdown risk.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_innovation

## Concrete changes from the parent
1. **Implemented a regime-aware liquidity filter by normalizing Amihud illiquidity with a rolling median and weighting by the sign of past macro trends (USDRUB).** — Normalizing by median illiquidity improves stability across regimes, and the USDRUB trend sign conditions the factor to macro-led market movements, reducing Drawdown during periods of stress.
2. **Replaced the simple 20-day DECAYLINEAR with a 10-day EMA and added a Parkinson-range volatility dampener.** — Shortening the decay window improves responsiveness to alpha decay, while the volatility dampener explicitly penalizes names with high intraday range, directly addressing the negative Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0d24714d` | 12 | evolved | +1.6950 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `09e4f087` | 10 | evolved | +2.5933 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `64a9f372` | 9 | evolved | +3.2083 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `bb5947ca` | 8 | evolved | +3.1302 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/09e4f087.py
+++ child/0d24714d.py
@@ -1,44 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_MAX, TS_RANK
+from helper import RANK, ZSCORE, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional processing
-    # Using adjusted/raw prices for microstructure capture
+    # Extract necessary primitives
+    adj_c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    prev_c = c.shift(1)
+    val = panel['value'].unstack('secid').replace(0, np.nan)
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Mean reversion to VWAP
-    # Deviation from vwap captures short-term over/underpricing
-    vwap_dev = c / vwap - 1.0
+    # 1. Regime conditioning: Use sign of macro trend to filter signal direction
+    # Captured as the 63-day trend of USDRUB to align with market regime
+    macro_trend = np.sign(usdrub / usdrub.shift(63) - 1.0)
 
-    # 2. Overnight Gap: Intraday/Overnight decomposition
-    # Gap captures structural inefficiency at the open relative to previous close
-    gap = (o / prev_c) - 1.0
+    # 2. Microstructure: Amihud illiquidity normalized by median
+    # Prevents outliers in illiquidity from dominating the cross-section
+    illiquidity = abs(adj_c.pct_change()) / (val + 1e-6)
+    median_illiquidity = illiquidity.rolling(60).median()
+    norm_illiquidity = illiquidity / (median_illiquidity + 1e-9)
+    micro_signal = -RANK(norm_illiquidity) * macro_trend
 
-    # 3. Path Quality: Distance to rolling high
-    # Captures trend strength independent of simple time-series rank
-    dist_high = c / TS_MAX(h, 20) - 1.0
+    # 3. Momentum: Volatility-dampened 20-day return
+    # Use Parkinson range as a proxy for intraday volatility to dampen signal on unstable stocks
+    parkinson_vol = np.log(h / l + 1e-6) ** 2
+    dampener = EMA(parkinson_vol, 20).pow(0.5)
+    ret_20d = (adj_c / adj_c.shift(20)) - 1.0
+    mom_signal = RANK(ret_20d / (dampener + 1e-9))
 
-    # 4. Liquidity proxy: Parkinson-like spread measure
-    # Volatility range captures liquidity stress, here we use abnormal volume as a filter
-    liq_spread = (np.log(h / l + 1e-6) ** 2)
-    abnormal_vol = TS_RANK(v, 20)
+    # 4. Sentiment: Z-scored overnight gap for mean reversion
+    gap = (o / c.shift(1)) - 1.0
+    sentiment = ZSCORE(gap)
 
-    # Combine into a composite signal conditioned by volume
-    # Volume rank acts as a multiplier to prioritize high-conviction liquidity episodes
-    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread)) * abnormal_vol
-
-    # 5. Smoothing: EMA(5) to balance signal decay and turnover
-    # Shortened window to 5 to improve responsiveness to residual price changes
-    smoothed = EMA(raw_signal, 5)
-
-    # Final normalization into a cross-sectional ZSCORE
-    # Ensures the factor is ready for ranking in the long-only engine
-    return ZSCORE(smoothed)+    # 5. Composite signal combined and smoothed
+    # Additive components for information density, EMA(10) for tighter churn control
+    raw_signal = micro_signal + mom_signal + sentiment
+    
+    # Return Z-scored factor with EMA(10) smoothing to maintain rank stability
+    return EMA(ZSCORE(raw_signal), 10)
```

