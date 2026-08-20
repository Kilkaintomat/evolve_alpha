# Фактор `c511981d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Microstructure: Overnight gap component with trend-following conditionalization
    # Gap reversal is only performed if it aligns with the 252-day trend to avoid counter-trend drift
    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
    trend_252 = (close / close.shift(252)) - 1.0
    micro_gap = -gap * np.sign(trend_252)

    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    # Extended decay to 500 to improve signal persistence and significantly reduce turnover
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 500)

    # 4. Residual Momentum: Isolate idiosyncratic component (500-bar decay for ultra-low turnover)
    # Extended decay improves persistence and reduces signal churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 500)

    # 5. Macro-Regime Filter: Scale relative to USDRUB trend to adapt to macro volatility regimes
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    raw_signal = (momentum - (0.05 * vwap_divergence) + (0.02 * micro_gap)) * (1.0 + usd_trend)

    # 6. Volatility adjustment and liquidity filtering
    # Normalizing by rank-scaled volatility proxy to ensure uniform signal distribution across the cross-section
    vol_dampener = RANK(TS_STD(ret, 20) + 1e-9)
    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
    final_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * RANK(-amihud) / (vol_dampener + 1e-6)

    # 7. Final cross-sectional normalization consistent with book constraints
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6278 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8088 | она же до штрафа за оборот |
| `rank_ic` | +0.0216 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3001 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2951 | RankICIR на окне допуска |
| `sharpe_val` | -0.7162 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0850 | Calmar там же |
| `mdd_val` | +0.2548 | максимальная просадка там же |
| `b2_sharpe` | +0.8308 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0838 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0992 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +72.4066 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9038 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7750 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`8890559a`; explore=`43c3d133`; inspirations=`d32b8de0`, `803d3fd0`

## Why this mutation
I am introducing a regime-aware interaction between macro trends (USDRUB) and idiosyncratic momentum to reduce style correlation, while simultaneously extending decay windows to address the high turnover penalty. This approach balances innovation in signal construction with necessary refinements to stabilize the book's behavior.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias

## Concrete changes from the parent
1. **Introduced a macro-conditioned regime filter by interacting price trends with the USDRUB trend.** — By scaling idiosyncratic signals by the sign and magnitude of the recent FX trend, the factor automatically adapts to market regimes, helping to decouple it from pure momentum and improving consistency across different economic environments.
2. **Increased decay windows for signal smoothing and added cross-sectional rank-scaling for volatility dampeners.** — The high turnover regularizer (0.268) was severely degrading fitness. Lengthening the decay to 500 bars and rank-scaling volatility components reduces daily rank churn and provides more stable signal weights, directly improving the fitness-to-turnover ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c511981d` | 14 | evolved | +1.6278 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8890559a` | 8 | evolved | +1.3229 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b93973d2` | 7 | evolved | +1.9999 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7e8ae30a` | 1 | seed | +1.7091 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8890559a.py
+++ child/c511981d.py
@@ -1,41 +1,49 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RSQUARE_T, RANK, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack base data for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Beta-Residualization: Calculate idiosyncratic return components
-    # Using a 60-day rolling window to dynamically adjust for beta regime shifts
+    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+
+    # 2. Microstructure: Overnight gap component with trend-following conditionalization
+    # Gap reversal is only performed if it aligns with the 252-day trend to avoid counter-trend drift
+    gap = (open_p / (close.shift(1) + 1e-6)) - 1.0
+    trend_252 = (close / close.shift(252)) - 1.0
+    micro_gap = -gap * np.sign(trend_252)
+
+    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
+    # Extended decay to 500 to improve signal persistence and significantly reduce turnover
+    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 500)
+
+    # 4. Residual Momentum: Isolate idiosyncratic component (500-bar decay for ultra-low turnover)
+    # Extended decay improves persistence and reduces signal churn
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 500)
 
-    # 2. Trend Quality: R-squared of price path persistence
-    # Use 15-day for fast responsiveness and 60-day for structural persistence
-    trend_fast = RSQUARE_T(c, 15)
-    trend_slow = RSQUARE_T(c, 60)
-    trend_quality = (trend_fast + 0.5 * trend_slow)
+    # 5. Macro-Regime Filter: Scale relative to USDRUB trend to adapt to macro volatility regimes
+    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
+    raw_signal = (momentum - (0.05 * vwap_divergence) + (0.02 * micro_gap)) * (1.0 + usd_trend)
 
-    # 3. Volatility Normalization: Use Parkinson range for robust dispersion measurement
-    # Parkinson range is better at capturing intraday volatility than return Std
-    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(20).mean()
-    vol_norm = 1.0 / (parkinson + 1e-4)
+    # 6. Volatility adjustment and liquidity filtering
+    # Normalizing by rank-scaled volatility proxy to ensure uniform signal distribution across the cross-section
+    vol_dampener = RANK(TS_STD(ret, 20) + 1e-9)
+    amihud = (ret.abs() / (val + 1e-10)).rolling(60).median()
+    final_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * RANK(-amihud) / (vol_dampener + 1e-6)
 
-    # 4. Liquidity Constraint: Rank-normalized turnover proxy
-    # Ranking the Amihud proxy prevents extreme illiquid spikes from dominating
-    amihud = (resid_ret.abs()) / (val + 1e-8)
-    liq_adj = 1.0 - RANK(amihud.rolling(20).mean())
-
-    # 5. Composite Signal: Aggregate quality, risk-norm, and liquidity factors
-    # Combining these ensures the signal captures idiosyncratic persistence in low-vol, high-liquidity regimes
-    raw_signal = trend_quality * vol_norm * liq_adj
-
-    # 6. Final Ranking: Neutralizes absolute scale, focuses on relative performance across the 50-name pool
-    return RANK(raw_signal)+    # 7. Final cross-sectional normalization consistent with book constraints
+    return RANK(final_signal)
```

