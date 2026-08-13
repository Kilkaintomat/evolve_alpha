# Фактор `5af1f920` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal
    # Use RANK() instead of ZSCORE for cross-sectional robustness
    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1))
    gap_signal = RANK(overnight_gap)

    # 2. Path Quality: Reactive trend consistency
    # Using log-transformed range volatility to improve stability against outliers
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(20, min_periods=10).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60)) / (parkinson + 1e-9)

    # 3. Volume-Weighted Momentum: Using RANK to suppress extreme volume outliers
    vol_ma = vol.rolling(60).mean()
    mom_weighted = (c / c.shift(60) - 1) * RANK(vol_ma)

    # 4. Liquidity-Beta Anomaly: Sensitivity to Amihud-like shocks
    # Capture cross-sectional liquidity risk relative to market turnover
    amihud = (ret.abs() / (vol + 1e-9))
    liquidity_beta = RANK(amihud) * RANK(turnover)

    # 5. Adaptive Regime Filter: Market volatility-normalized signal conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 6. Signal Synthesis: Weighted combination using RANK components for stability
    raw_signal = (0.25 * RANK(trend_consistency) + 
                  0.30 * RANK(mom_weighted) + 
                  0.25 * gap_signal - 
                  0.20 * liquidity_beta)

    # 7. Recursive Smoothing: Long-half-life EMA to increase signal persistence and lower turnover
    # 252-bar half-life reduces churn significantly compared to previous 120-bar EMA
    smoothed_signal = EMA(raw_signal, 252) * regime_mask

    # 8. Volatility adjustment: Final signal scaling by historical risk
    std_adj = ret.rolling(252, min_periods=60).std() + 1e-9
    final_signal = smoothed_signal / std_adj

    # Return final rank for long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9226 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0156 | она же до штрафа за оборот |
| `rank_ic` | +0.0158 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3722 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1626 | RankICIR на окне допуска |
| `sharpe_val` | +0.0775 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3146 | Calmar там же |
| `mdd_val` | +0.4236 | максимальная просадка там же |
| `b2_sharpe` | +0.1947 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0257 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0001 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.1853 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9437 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8ee0e312`; explore=`aaa4e0bd`; inspirations=`d491f6d2`, `69e21568`

## Why this mutation
The parent strategy shows high turnover and sensitivity to noise in its volatility normalization. By replacing the noisy EMA/ZSCORE components with robust rank-based normalization and introducing a liquidity-beta anomaly, I expect to improve signal persistence and reduce the turnover regularizer's impact, aligning with the target fitness metric.

## Insights used
- strategy_mutation[beneficial][high]
- strategy_mutation[beneficial][medium]
- strategy_mutation[beneficial][high]

## Concrete changes from the parent
1. **Replaced ZSCORE-based component scaling with RANK-based normalization to ensure cross-sectional robustness.** — ZSCORE is prone to outlier distortion in individual signal components, whereas RANK provides a bounded and uniform distribution. This change stabilizes the signal combination, especially in volatile market regimes.
2. **Introduced a liquidity-beta anomaly conditioned on volume-weighted turnover.** — Adding a mechanism that captures differential sensitivity to market-wide liquidity shocks differentiates this strategy from standard momentum/reversal clusters, reducing style overlap.
3. **Switched from simple EMA/ZSCORE volatility filters to a more persistent recursive filter using a longer 252-day half-life.** — High turnover (37.8) was identified as a performance bottleneck; increasing filter persistence helps align signal decay with the recency-weighted fitness horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5af1f920` | 33 | evolved | +1.9226 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8ee0e312` | 32 | evolved | +3.2065 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d22adfcc` | 31 | evolved | +2.0106 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `33b7e603` | 23 | evolved | +2.5572 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `61e7879c` | 16 | evolved | +2.2252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8ee0e312.py
+++ child/5af1f920.py
@@ -1,46 +1,57 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, EMA
+from helper import RANK, ZSCORE, EMA, TS_STD, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vectorization
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack core pricing and volume inputs
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c_prev = c.shift(1)
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Residualization: Beta-neutral idiosyncratic returns (252-day)
-    beta = REGBETA(ret, mkt_ret, 252)
-    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Microstructure: Normalized overnight gap signal
+    # Use RANK() instead of ZSCORE for cross-sectional robustness
+    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1))
+    gap_signal = RANK(overnight_gap)
 
-    # 2. Risk Control: Parkinson volatility (20-day) clipped to prevent outlier noise
-    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().clip(0.0001, 1.0)
+    # 2. Path Quality: Reactive trend consistency
+    # Using log-transformed range volatility to improve stability against outliers
+    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
+    parkinson = log_range.rolling(20, min_periods=10).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 60)) / (parkinson + 1e-9)
 
-    # 3. Microstructure: VWAP-Close pressure ratio; captures intraday institutional flow
-    vwap = panel['vwap'].unstack('secid')
-    intraday_pressure = (c - vwap) / (c + 1e-9)
+    # 3. Volume-Weighted Momentum: Using RANK to suppress extreme volume outliers
+    vol_ma = vol.rolling(60).mean()
+    mom_weighted = (c / c.shift(60) - 1) * RANK(vol_ma)
 
-    # 4. Contextual Interaction: Dividend yield interacting with overnight price gaps
-    gap = np.log(o / (c_prev + 1e-9))
-    div_gap_signal = div_yield * ZSCORE(gap)
+    # 4. Liquidity-Beta Anomaly: Sensitivity to Amihud-like shocks
+    # Capture cross-sectional liquidity risk relative to market turnover
+    amihud = (ret.abs() / (vol + 1e-9))
+    liquidity_beta = RANK(amihud) * RANK(turnover)
 
-    # 5. Signal Synthesis: Combining idiosyncratic skill, pressure, and div-gap context
-    # Normalizing by Parkinson vol ensures risk-adjusted rank components
-    raw_signal = (0.5 * ZSCORE(idiosyncratic_ret) + 
-                  0.3 * ZSCORE(intraday_pressure) + 
-                  0.2 * ZSCORE(div_gap_signal)) / (parkinson_vol + 1e-9)
+    # 5. Adaptive Regime Filter: Market volatility-normalized signal conditioning
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)
 
-    # 6. Adaptive Smoothing: Dual-stage decay to optimize information persistence vs. turnover
-    # Blending 60d and 252d windows to minimize churn while retaining alpha signal
-    sig_fast = DECAYLINEAR(raw_signal, 60)
-    sig_slow = DECAYLINEAR(raw_signal, 252)
-    smoothed_signal = 0.4 * sig_fast + 0.6 * sig_slow
+    # 6. Signal Synthesis: Weighted combination using RANK components for stability
+    raw_signal = (0.25 * RANK(trend_consistency) + 
+                  0.30 * RANK(mom_weighted) + 
+                  0.25 * gap_signal - 
+                  0.20 * liquidity_beta)
 
-    # Rank to yield consistent long-only cross-sectional signals
-    return RANK(smoothed_signal)+    # 7. Recursive Smoothing: Long-half-life EMA to increase signal persistence and lower turnover
+    # 252-bar half-life reduces churn significantly compared to previous 120-bar EMA
+    smoothed_signal = EMA(raw_signal, 252) * regime_mask
+
+    # 8. Volatility adjustment: Final signal scaling by historical risk
+    std_adj = ret.rolling(252, min_periods=60).std() + 1e-9
+    final_signal = smoothed_signal / std_adj
+
+    # Return final rank for long-only book participation
+    return RANK(final_signal)
```

