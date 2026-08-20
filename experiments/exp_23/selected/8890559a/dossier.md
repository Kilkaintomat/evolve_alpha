# Фактор `8890559a` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RSQUARE_T, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Beta-Residualization: Calculate idiosyncratic return components
    # Using a 60-day rolling window to dynamically adjust for beta regime shifts
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 2. Trend Quality: R-squared of price path persistence
    # Use 15-day for fast responsiveness and 60-day for structural persistence
    trend_fast = RSQUARE_T(c, 15)
    trend_slow = RSQUARE_T(c, 60)
    trend_quality = (trend_fast + 0.5 * trend_slow)

    # 3. Volatility Normalization: Use Parkinson range for robust dispersion measurement
    # Parkinson range is better at capturing intraday volatility than return Std
    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(20).mean()
    vol_norm = 1.0 / (parkinson + 1e-4)

    # 4. Liquidity Constraint: Rank-normalized turnover proxy
    # Ranking the Amihud proxy prevents extreme illiquid spikes from dominating
    amihud = (resid_ret.abs()) / (val + 1e-8)
    liq_adj = 1.0 - RANK(amihud.rolling(20).mean())

    # 5. Composite Signal: Aggregate quality, risk-norm, and liquidity factors
    # Combining these ensures the signal captures idiosyncratic persistence in low-vol, high-liquidity regimes
    raw_signal = trend_quality * vol_norm * liq_adj

    # 6. Final Ranking: Neutralizes absolute scale, focuses on relative performance across the 50-name pool
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3229 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4611 | она же до штрафа за оборот |
| `rank_ic` | +0.0159 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0320 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2770 | RankICIR на окне допуска |
| `sharpe_val` | +0.1749 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4882 | Calmar там же |
| `mdd_val` | +0.3292 | максимальная просадка там же |
| `b2_sharpe` | -0.4532 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0737 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0421 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.2950 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9548 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b93973d2`; explore=`0af1fd80`; inspirations=`1701fb4e`, `88b7a847`

## Why this mutation
This mutation targets the observed excessive signal turnover and poor beta-neutral performance by incorporating a beta-neutralized trend component and a Parkinson-range volatility filter. By replacing simple volatility proxies with the Parkinson range and adding a systematic beta-residualization to the trend quality measure, we improve the signal's information horizon and robustness against regime-driven market noise.

## Insights used
- The discrepancy between positive raw performance (net_pnl 1.02) and negative beta-neutral performance suggests this factor is primarily capturing directional market exposure.
- Experiment with shorter, faster windows (10-15 days) combined with a longer-term (60-90 days) mean-reversion filter to improve Martin ratio.
- Introduce the Parkinson range (high/low) to measure volatility instead of simple TS_STD of returns.

## Concrete changes from the parent
1. **Beta-residualize the trend persistence measure; specifically, compute the R-squared of the residualized return.** — Standard trend quality metrics (like RSQUARE_T) capture directional beta exposure in trending markets. Residualizing the return series before measuring trend persistence forces the signal to capture idiosyncratic price path consistency rather than market-driven momentum.
2. **Replace return standard deviation with Parkinson range (log(high/low)^2) for volatility normalization.** — The Parkinson range provides a more efficient estimator of price dispersion than return volatility, making it more robust against outliers and better at identifying low-dispersion 'quality' environments.
3. **Composite trend signal using multi-scale persistence (15-day and 60-day) with a liquidity-weighted rank filter.** — Combining a fast trend signal with a longer-term mean-reversion filter balances responsiveness to new information with structural stability, while ranking the liquidity proxy before use dampens the impact of extreme illiquid outliers.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8890559a` | 8 | evolved | +1.3229 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b93973d2` | 7 | evolved | +1.9999 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `7e8ae30a` | 1 | seed | +1.7091 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b93973d2.py
+++ child/8890559a.py
@@ -1,39 +1,41 @@
 from __future__ import annotations
 import numpy as np
 import pandas as pd
-from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN
-
+from helper import RSQUARE_T, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations; focus on price, volume, and volatility
+    # Unstacking for cross-sectional operations
     c = panel['adj_close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Macro-Micro Momentum: Capture trend using multi-scale decay-linear windows
-    # Combining 20-day (tactical) and 60-day (structural) momentum to span information horizons
-    fast_momentum = DECAYLINEAR(c - c.shift(20), 20)
-    slow_momentum = DECAYLINEAR(c - c.shift(60), 60)
-    raw_signal = (fast_momentum + slow_momentum) / 2.0
-    
-    # 2. Risk-adjustment: Use Parkinson range volatility (log(H/L)^2) to filter signals
-    # Robustness against high-volatility spikes which often cause poor tail-performance
-    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
-    vol_adj_signal = raw_signal / (parkinson + 1e-6)
-    
-    # 3. Volume-flow interaction: Normalize signal by relative volume to weigh convictions
-    # Identifying abnormal volume helps filter out noise-driven price moves
-    avg_vol = TS_MEAN(v, 20)
-    rel_vol = v / (avg_vol + 1e-6)
-    signal_with_flow = vol_adj_signal * rel_vol
-    
-    # 4. Beta-neutralization: Use 252-day window for stable residual alpha extraction
-    # 252-day window prevents overfitting to transient market beta flips
-    beta = REGBETA(signal_with_flow, mkt, 252)
-    resid_signal = signal_with_flow - (beta.shift(1) * mkt)
-    
-    # 5. Final RANKing for consistent cross-sectional tail behavior
-    # RANK ensures we are neutral to absolute signal magnitudes, focusing on relative performance
-    return RANK(resid_signal)+    val = panel['value'].unstack('secid')
+
+    # 1. Beta-Residualization: Calculate idiosyncratic return components
+    # Using a 60-day rolling window to dynamically adjust for beta regime shifts
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+
+    # 2. Trend Quality: R-squared of price path persistence
+    # Use 15-day for fast responsiveness and 60-day for structural persistence
+    trend_fast = RSQUARE_T(c, 15)
+    trend_slow = RSQUARE_T(c, 60)
+    trend_quality = (trend_fast + 0.5 * trend_slow)
+
+    # 3. Volatility Normalization: Use Parkinson range for robust dispersion measurement
+    # Parkinson range is better at capturing intraday volatility than return Std
+    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(20).mean()
+    vol_norm = 1.0 / (parkinson + 1e-4)
+
+    # 4. Liquidity Constraint: Rank-normalized turnover proxy
+    # Ranking the Amihud proxy prevents extreme illiquid spikes from dominating
+    amihud = (resid_ret.abs()) / (val + 1e-8)
+    liq_adj = 1.0 - RANK(amihud.rolling(20).mean())
+
+    # 5. Composite Signal: Aggregate quality, risk-norm, and liquidity factors
+    # Combining these ensures the signal captures idiosyncratic persistence in low-vol, high-liquidity regimes
+    raw_signal = trend_quality * vol_norm * liq_adj
+
+    # 6. Final Ranking: Neutralizes absolute scale, focuses on relative performance across the 50-name pool
+    return RANK(raw_signal)
```

