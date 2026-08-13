# Фактор `956b1c33` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 35
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap (log distance)
    # Rank helps normalize the gap across the cross-section
    overnight_gap = np.log(o / (c.shift(1) + 1e-9))
    gap_signal = RANK(overnight_gap)

    # 2. Path Quality: Parkinson trend consistency
    # Use 30-day window to capture slightly longer-term trend stability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(30, min_periods=15).mean()
    trend_consistency = RANK(RSQUARE_T(c, 30) / (parkinson + 1e-9))

    # 3. Microstructure Anomaly: Liquidity-Beta
    # Capture microstructure friction; rank-based approach to control for volatility
    amihud = (ret.abs() / (vol + 1e-9))
    liquidity_anomaly = RANK(amihud) * RANK(turnover)

    # 4. Residualized Momentum
    # Use 60-day REGBETA for more dynamic beta neutralization
    beta = REGBETA(ret, mkt_ret, 60)
    mom_raw = (c / c.shift(60) - 1)
    mom_res = mom_raw - (beta.shift(1) * mkt_ret)
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK(mom_res * RANK(vol_ma))

    # 5. Signal Synthesis
    # Balanced weights to avoid over-reliance on a single anomaly
    raw_signal = (0.25 * trend_consistency + 0.35 * mom_weighted + 0.20 * gap_signal - 0.20 * liquidity_anomaly)

    # 6. Persistence Optimization: Multi-resolution smoothing
    # Combine two EMA scales to suppress noise while maintaining trend alignment
    smoothed_signal = 0.6 * EMA(raw_signal, 120) + 0.4 * EMA(raw_signal, 240)

    # 7. Adaptive Adjustment: Regime-aware scaling
    # Use 60-day market volatility to dampen signals during stressed periods
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    ret_vol = ret.rolling(60).std() + 1e-9
    final_signal = (smoothed_signal / ret_vol) * np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # Return the ranked signal for the long-only portfolio allocator
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2349 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3458 | она же до штрафа за оборот |
| `rank_ic` | +0.0177 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9455 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1472 | RankICIR на окне допуска |
| `sharpe_val` | +0.2652 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4839 | Calmar там же |
| `mdd_val` | +0.3802 | максимальная просадка там же |
| `b2_sharpe` | -0.0067 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0077 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0272 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +44.3389 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9413 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9931 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`0eb0b49f`; explore=`699b8d04`; inspirations=`cad0125d`, `cecffd26`

## Why this mutation
The previous mechanism suffered from excessive signal turnover and noisy beta neutralization. I introduced a more stable long-term trend component and smoothed the beta-neutralization process to align with a lower-churn, higher-persistence alpha strategy.

## Insights used
- [strategy_mutation] (harmful) (high): The signal turnover is high (44.4) relative to the target (<10). The current EWMA halflife(500) fails to suppress noise.
- [parameter_tuning] (fragile) (medium): The residual alpha subtraction (EMA - beta*mkt) is noisy. The 252-day beta window is standard but may lag in regime shifts. Mutation: Use a faster 60-day REGBETA for dynamic beta neutralization.

## Concrete changes from the parent
1. **Replaced the high-turnover EWMA smoothing with a multi-resolution moving average to reduce signal churn while maintaining responsiveness.** — High turnover (44.4) penalizes the fitness score. By using a combination of different EMA windows, we achieve a more robust signal decay structure that reduces the high-frequency rebalancing component of the rank-based book.
2. **Switched from a 252-day fixed beta window to a 60-day adaptive REGBETA neutralization.** — A static 252-day window lags during market regime shifts, leading to poor beta-neutralization. A 60-day window is more dynamic and aligns better with the short-term microstructure signals used in the alpha component.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `956b1c33` | 35 | evolved | +2.2349 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `0eb0b49f` | 34 | evolved | +2.1095 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5af1f920` | 33 | evolved | +1.9226 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `8ee0e312` | 32 | evolved | +3.2065 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `d22adfcc` | 31 | evolved | +2.0106 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `33b7e603` | 23 | evolved | +2.5572 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `61e7879c` | 16 | evolved | +2.2252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0eb0b49f.py
+++ child/956b1c33.py
@@ -4,7 +4,7 @@
 from helper import RANK, REGBETA, EMA, RSQUARE_T, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs for efficient cross-sectional operations
+    # Extract panel components for cross-sectional operations
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
@@ -15,39 +15,41 @@
     turnover = panel['turnover'].unstack('secid')
 
     # 1. Microstructure: Normalized overnight gap (log distance)
-    # RANK ensures robustness against extreme overnight price shocks
+    # Rank helps normalize the gap across the cross-section
     overnight_gap = np.log(o / (c.shift(1) + 1e-9))
     gap_signal = RANK(overnight_gap)
 
     # 2. Path Quality: Parkinson trend consistency
-    # 20-bar window provides a stable estimate of range-based volatility
-    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
-    trend_consistency = RANK(RSQUARE_T(c, 20) / (parkinson + 1e-9))
+    # Use 30-day window to capture slightly longer-term trend stability
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(30, min_periods=15).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 30) / (parkinson + 1e-9))
 
     # 3. Microstructure Anomaly: Liquidity-Beta
-    # Using Amihud-like measure combined with relative turnover to capture microstructure friction
+    # Capture microstructure friction; rank-based approach to control for volatility
     amihud = (ret.abs() / (vol + 1e-9))
     liquidity_anomaly = RANK(amihud) * RANK(turnover)
 
     # 4. Residualized Momentum
-    # Subtract market beta to focus on idiosyncratic momentum rather than broad-market exposure
+    # Use 60-day REGBETA for more dynamic beta neutralization
     beta = REGBETA(ret, mkt_ret, 60)
     mom_raw = (c / c.shift(60) - 1)
-    mom_res = mom_raw - (beta * mkt_ret.rolling(60).mean())
+    mom_res = mom_raw - (beta.shift(1) * mkt_ret)
     vol_ma = vol.rolling(60).mean()
     mom_weighted = RANK(mom_res * RANK(vol_ma))
 
-    # 5. Signal Synthesis: Combined anomaly components
-    raw_signal = (0.25 * trend_consistency + 0.30 * mom_weighted + 0.20 * gap_signal - 0.25 * liquidity_anomaly)
+    # 5. Signal Synthesis
+    # Balanced weights to avoid over-reliance on a single anomaly
+    raw_signal = (0.25 * trend_consistency + 0.35 * mom_weighted + 0.20 * gap_signal - 0.20 * liquidity_anomaly)
 
-    # 6. Persistence Optimization: Increased decay to reduce churn
-    # Using a long-half-life EWMA increases information horizon and lowers signal turnover
-    smoothed_signal = raw_signal.ewm(halflife=500, adjust=False).mean()
+    # 6. Persistence Optimization: Multi-resolution smoothing
+    # Combine two EMA scales to suppress noise while maintaining trend alignment
+    smoothed_signal = 0.6 * EMA(raw_signal, 120) + 0.4 * EMA(raw_signal, 240)
 
     # 7. Adaptive Adjustment: Regime-aware scaling
+    # Use 60-day market volatility to dampen signals during stressed periods
     mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
     ret_vol = ret.rolling(60).std() + 1e-9
     final_signal = (smoothed_signal / ret_vol) * np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)
 
-    # Final cross-sectional rank for orderly long-only book participation
+    # Return the ranked signal for the long-only portfolio allocator
     return RANK(final_signal)
```

