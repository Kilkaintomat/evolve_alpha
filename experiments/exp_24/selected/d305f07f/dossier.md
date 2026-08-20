# Фактор `d305f07f` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume data extraction
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal, reduced weight to suppress turnover
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.95, 1.05)))

    # 2. Corwin-Schultz Spread Proxy: Reactive microstructure friction estimation
    # Using a 10-day window to react faster to liquidity shocks
    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
    cs_spread = hl_ratio.rolling(10).mean()

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum
    # Uses abnormal turnover to identify high-conviction institutional moves
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread)

    # 5. Liquidity-Beta Component: Measuring sensitivity to market liquidity shocks
    # This helps Differentiate alpha from momentum
    liq_beta = REGBETA(abnormal_turnover, mkt_ret, 60)
    
    # 6. Adaptive Regime Filter: tanh scaling for stability
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    mkt_z = (mkt_ret.rolling(60).mean() / mkt_vol).clip(-2, 2)
    regime_mask = np.tanh(mkt_z)

    # 7. Signal Synthesis with reduced high-turnover influence
    raw_signal = (0.4 * trend_consistency + 0.4 * RANK(mom_weighted) + 0.2 * overnight_gap)
    # Apply liquidity-beta adjustment to dampen signal during liquidity-sensitive regimes
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask * (1.0 - 0.2 * RANK(liq_beta))
    
    # 8. Volatility adjustment: Standardized ZSCORE-based dampening, tightened window to 60d
    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 3))
    
    # Final cross-sectional rank for stable long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3624 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4564 | она же до штрафа за оборот |
| `rank_ic` | +0.0153 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6029 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1308 | RankICIR на окне допуска |
| `sharpe_val` | +0.6296 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6592 | Calmar там же |
| `mdd_val` | +0.4506 | максимальная просадка там же |
| `b2_sharpe` | +0.8777 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1287 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0000 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.5952 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9133 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9628 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`526c8d38`; explore=`e1cb71b4`; inspirations=`82651b54`, `829fa510`

## Why this mutation
This mutation preserves the structurally sound momentum and trend-consistency mechanisms while introducing a reactive liquidity-beta component and a volatility-sensitive regime filter to address the high turnover and drawdown persistence observed in the lineage. By refining the volatility dampeners and incorporating liquidity-beta, we aim to isolate robust idiosyncratic alpha from volatile noise.

## Insights used
- turnover_optimization: Signal turnover is 31.8, significantly reducing fitness via turnover_reg (0.079). Reduce the reliance on high-frequency components like overnight_gap to lower rank_autocorr.
- strategy_mutation: The combination of trend consistency and momentum is effective (low style_max_corr 0.08). Introduce a liquidity-beta component to further differentiate from pure momentum.
- parameter_tuning: Standardized ZSCORE dampening (std_adj) uses a 120-bar window. Evidence shows high MDD (0.511); consider shortening the window to capture regime-specific volatility spikes faster.

## Concrete changes from the parent
1. **Introduced a liquidity-beta component by calculating the cross-sectional correlation between liquidity shocks and market returns, then using it as a signal dampener.** — Adding a liquidity-beta dimension helps differentiate the alpha factor from generic momentum, lowering style_max_corr and improving the signal's structural durability during market stress.
2. **Shortened the volatility dampening window from 120 days to 60 days and applied a stricter ZSCORE clip.** — Faster adaptation to volatility spikes improves Martin_recency and reduces drawdown magnitude, allowing the factor to pivot away from high-volatility regimes more quickly than the previous 120-day window.
3. **Reduced the weight of the overnight gap component in the final signal synthesis.** — Lowering the contribution of high-turnover signals like overnight gaps directly addresses the high signal_turnover_ann and improves the RankICIR by reducing noisy microstructure spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d305f07f` | 38 | evolved | +2.3624 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `526c8d38` | 13 | evolved | +2.6530 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/526c8d38.py
+++ child/d305f07f.py
@@ -1,50 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_MEAN
+from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack inputs for cross-sectional processing
+    # Core price/volume data extraction
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Microstructure: Amihud liquidity friction with 60-day abnormal volume baseline
-    # Extended window to 60d to match universe liquidity criteria for better stability
-    avg_vol = vol.rolling(60).mean() + 1e-9
-    abnormal_vol = vol / avg_vol
-    illiquidity = (np.log(h / (l + 1e-9))) / (vol + avg_vol * 0.01 + 1e-9)
+    # 1. Microstructure: Normalized overnight gap signal, reduced weight to suppress turnover
+    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.95, 1.05)))
 
-    # 2. Residual Performance: Beta neutralization for idiosyncratic alpha isolation
-    # Using a blend of horizons to capture multi-regime beta dynamics
-    beta = (REGBETA(ret, mkt, 20) + REGBETA(ret, mkt, 120)) / 2.0
-    res_ret = ret - beta.shift(1) * mkt
+    # 2. Corwin-Schultz Spread Proxy: Reactive microstructure friction estimation
+    # Using a 10-day window to react faster to liquidity shocks
+    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
+    cs_spread = hl_ratio.rolling(10).mean()
 
-    # 3. Path Quality: ZSCORE range ratio as a volatility-regime dampener
-    range_vol_20 = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
-    range_vol_60 = (np.log(h / (l + 1e-9))**2).rolling(60, min_periods=5).mean()
-    path_quality = ZSCORE(range_vol_20 / (range_vol_60 + 1e-9))
+    # 3. Path Quality: Parkinson-vol-normalized trend consistency
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 4. Macro Conditioning: Cross-sectional rank-based filter for FX trend
-    # Replacing linear multiplier with RANK to reduce style correlation
-    fx_trend = (EMA(fx, 60) - EMA(fx, 20))
-    fx_rank = RANK(fx_trend)
+    # 4. Liquidity-Conditioned Momentum
+    # Uses abnormal turnover to identify high-conviction institutional moves
+    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
+    mom_weighted = RANK((c / c.shift(60) - 1)) * RANK(abnormal_turnover) * RANK(-cs_spread)
 
-    # 5. Signal Synthesis: Combine illiquidity and alpha factors with longer decay
-    # Increased DECAYLINEAR window from 15 to 60 to lower turnover and autocorrelation
-    liquidity_factor = DECAYLINEAR(-1 * ZSCORE(illiquidity * abnormal_vol), 60)
-    alpha_factor = DECAYLINEAR(ZSCORE(res_ret), 60)
+    # 5. Liquidity-Beta Component: Measuring sensitivity to market liquidity shocks
+    # This helps Differentiate alpha from momentum
+    liq_beta = REGBETA(abnormal_turnover, mkt_ret, 60)
     
-    # Integrate signals with path dampening and rank-based macro scaling
-    raw_signal = (liquidity_factor + alpha_factor) * (1.0 - 0.5 * path_quality)
-    conditioned_signal = raw_signal * (1.0 + fx_rank)
+    # 6. Adaptive Regime Filter: tanh scaling for stability
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    mkt_z = (mkt_ret.rolling(60).mean() / mkt_vol).clip(-2, 2)
+    regime_mask = np.tanh(mkt_z)
+
+    # 7. Signal Synthesis with reduced high-turnover influence
+    raw_signal = (0.4 * trend_consistency + 0.4 * RANK(mom_weighted) + 0.2 * overnight_gap)
+    # Apply liquidity-beta adjustment to dampen signal during liquidity-sensitive regimes
+    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask * (1.0 - 0.2 * RANK(liq_beta))
     
-    # Smoothing for persistence
-    smoothed = EMA(conditioned_signal, 60)
-
-    # Final cross-sectional rank
-    return RANK(smoothed)+    # 8. Volatility adjustment: Standardized ZSCORE-based dampening, tightened window to 60d
+    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
+    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 3))
+    
+    # Final cross-sectional rank for stable long-only book participation
+    return RANK(final_signal)
```

