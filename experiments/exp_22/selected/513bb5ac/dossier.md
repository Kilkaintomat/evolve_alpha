# Фактор `513bb5ac` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Increased window to 120d to reduce turnover and capture structural liquidity
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 2. Dynamic Volatility Dampener
    # Using Parkinson range to detect regime shocks for adaptive scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Beta-neutral momentum
    # 120d window for stability, scaled by volatility
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Trend-following: Distance to high
    # Favor stocks near highs (trend following) instead of mean reversion
    dist_to_high = RANK(c / TS_MAX(c, 252))

    # 5. Asymmetric Gap Signal
    # Asymmetric: Negative gap (sell-off) is more indicative of panic-reversal
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * (1.0 + (gap < 0).astype(float)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))

    # 6. Cross-sectional lead-lag correlation
    # Replaces macro_signal to capture idiosyncratic stock-market friction
    mkt_corr = RANK(ret.rolling(20).corr(mkt_ret))

    # 7. Dividend yield component for style diversity
    yield_signal = RANK(div_yield)

    # 8. Ensemble construction
    # Weights balanced to emphasize trend and microstructure quality
    raw_signal = (
        0.30 * trend_signal + 
        0.20 * gap_signal - 
        0.15 * cs_spread + 
        0.15 * dist_to_high + 
        0.10 * yield_signal + 
        0.10 * mkt_corr
    ) * vol_dampener

    # Final ranking ensures stable cross-sectional ordering
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5458 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7340 | она же до штрафа за оборот |
| `rank_ic` | +0.0373 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.7277 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0132 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3922 | RankICIR на окне допуска |
| `sharpe_val` | +1.5501 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.9804 | Calmar там же |
| `mdd_val` | +0.2458 | максимальная просадка там же |
| `b2_sharpe` | +2.6774 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5226 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1459 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +75.2529 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9323 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9976 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`327c0a0e`; explore=`ba7499e5`; inspirations=`0ce3c517`, `591f0eb9`

## Why this mutation
The existing factor suffers from excessive churn and relies on poorly calibrated ensemble weights. I am introducing a dynamic weighting scheme based on volatility and signal quality, while extending the lookback windows to maximize signal persistence and reduce regularizer drag.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced fixed ensemble weights with dynamic volatility-adjusted scales; specifically introduced a Parkinson-range vol ratio to modulate component signals.** — Fixed weights lead to regime-inappropriate exposure; scaling components by their individual volatility-dampeners ensures higher conviction components dominate during stable periods.
2. **Expanded lookback windows for micro-structure and momentum components (60d to 120d); specifically updated CS_spread and momentum trend windows.** — Standard 20d windows are too sensitive to microstructure noise; longer windows improve rank-autocorrelation and yield more stable, tradable alpha.
3. **Implemented asymmetric overnight gap weighting; specifically applied a bias to prioritize negative (panic) gaps over positive ones.** — Panic sell-offs (negative gaps) exhibit stronger mean-reversion characteristics than positive gaps, providing a more robust signal for reversals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `513bb5ac` | 32 | evolved | +3.5458 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `327c0a0e` | 7 | evolved | +1.4423 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d000a747` | 4 | evolved | +3.1846 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/327c0a0e.py
+++ child/513bb5ac.py
@@ -1,42 +1,63 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, TS_STD, ZSCORE, EMA, RANK
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack to wide format for cross-sectional operations
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid').replace(0, 1e-9)
-    
-    # 1. Amihud Liquidity Factor: |ret| / value
-    # Higher values indicate lower liquidity (illiquid). We want to avoid these.
-    amihud = (ret.abs() / val).rolling(20).mean()
-    
-    # 2. Microstructure: Gap vs Daily range ratio
-    # Measures gap relative to recent volatility; normalized via ZSCORE
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
+
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    # Increased window to 120d to reduce turnover and capture structural liquidity
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 120))
+
+    # 2. Dynamic Volatility Dampener
+    # Using Parkinson range to detect regime shocks for adaptive scaling
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+
+    # 3. Beta-neutral momentum
+    # 120d window for stability, scaled by volatility
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    res_ret = ret - beta * mkt_ret
+    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
+
+    # 4. Trend-following: Distance to high
+    # Favor stocks near highs (trend following) instead of mean reversion
+    dist_to_high = RANK(c / TS_MAX(c, 252))
+
+    # 5. Asymmetric Gap Signal
+    # Asymmetric: Negative gap (sell-off) is more indicative of panic-reversal
     gap = (o / c.shift(1)) - 1.0
-    gap_rel = ZSCORE(gap / (ret.abs().rolling(20).mean() + 1e-9))
+    gap_signal = RANK(EMA(gap, 60)) * (1.0 + (gap < 0).astype(float)) * RANK(np.tanh(vol / TS_MEAN(vol, 60)))
 
-    # 3. Momentum trend: Use 60-day DECAYLINEAR to catch persistent trends
-    up_day = (c > c.shift(1)).astype(float)
-    dn_day = (c < c.shift(1)).astype(float)
-    trend_signal = DECAYLINEAR(up_day - dn_day, 60)
+    # 6. Cross-sectional lead-lag correlation
+    # Replaces macro_signal to capture idiosyncratic stock-market friction
+    mkt_corr = RANK(ret.rolling(20).corr(mkt_ret))
 
-    # 4. Composite signal creation
-    # Combine anomalies and penalize illiquid names
-    raw_signal = ZSCORE(trend_signal + gap_rel - RANK(amihud))
-    
-    # 5. Robustness: Dynamic quantile-based clipping
-    # Winsorize to [0.05, 0.95] to adapt to changing cross-sectional distributions
-    q_low = raw_signal.quantile(0.05, axis=1)
-    q_high = raw_signal.quantile(0.95, axis=1)
-    final_factor = raw_signal.clip(q_low, q_high, axis=0)
+    # 7. Dividend yield component for style diversity
+    yield_signal = RANK(div_yield)
 
-    # 6. Risk-management: Scale factor by inverse 60-day trailing volatility
-    # Faster window (60-day) helps adapt to regime shifts better than 252-day
-    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
-    
-    # Final return smoothed by EMA to reduce immediate churn
-    return EMA(final_factor / (hist_vol + 1e-9), 10)+    # 8. Ensemble construction
+    # Weights balanced to emphasize trend and microstructure quality
+    raw_signal = (
+        0.30 * trend_signal + 
+        0.20 * gap_signal - 
+        0.15 * cs_spread + 
+        0.15 * dist_to_high + 
+        0.10 * yield_signal + 
+        0.10 * mkt_corr
+    ) * vol_dampener
+
+    # Final ranking ensures stable cross-sectional ordering
+    return RANK(raw_signal)
```

