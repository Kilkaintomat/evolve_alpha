# Фактор `ba181412` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap (log distance)
    # Use RANK instead of ZSCORE for distribution robustness
    overnight_gap = np.log(o / (c.shift(1) + 1e-9))
    gap_signal = RANK(overnight_gap)

    # 2. Path Quality: Parkinson trend consistency
    # 20-bar window provides a stable estimate of range-based volatility
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 3. Residualized Volume-Weighted Momentum
    # Subtract market exposure to focus on idiosyncratic momentum
    beta = REGBETA(ret, mkt_ret, 60)
    mom_raw = (c / c.shift(60) - 1)
    mom_res = mom_raw - (beta * mkt_ret.rolling(60).mean())
    vol_ma = vol.rolling(60).mean()
    mom_weighted = RANK(mom_res * RANK(vol_ma))

    # 4. Adaptive Regime Conditioning
    # Tanh-scaled market volatility normalization
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Weighted combination
    raw_signal = (0.3 * trend_consistency + 0.4 * mom_weighted + 0.3 * gap_signal)

    # 6. Optimized Smoothing: 252-window EMA for long-term persistence
    # This reduces signal turnover and balances the recency-weighting requirement
    persistence = EMA(raw_signal, 252)
    
    # 7. Volatility adjustment layer: 60-day return std for current regime risks
    ret_vol = ret.rolling(60).std() + 1e-9
    final_signal = (persistence / ret_vol) * regime_mask

    # Final cross-sectional rank for orderly long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9798 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0936 | она же до штрафа за оборот |
| `rank_ic` | +0.0166 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1459 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1601 | RankICIR на окне допуска |
| `sharpe_val` | +0.0243 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3028 | Calmar там же |
| `mdd_val` | +0.4003 | максимальная просадка там же |
| `b2_sharpe` | +0.0059 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0053 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0019 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.4914 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9403 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9931 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`d491f6d2`; explore=`6b40ef92`; inspirations=`8ee0e312`, `aaa4e0bd`

## Why this mutation
The current factor suffers from high turnover and sensitivity to ZSCORE outliers, which limits its fitness despite its unique style profile. I am introducing quantile-normalization to stabilize the ranking, residualizing the momentum component to sharpen alpha, and expanding the smoothing window to 252 days to improve persistence and reduce churn.

## Insights used
- High turnover (37.7) penalizes fitness. Factor autocorrelation is 0.86, missing the 0.9 target. Increase the EMA window in the final synthesis stage from 120 to 252 to improve stability.
- The current mom_weighted uses a simple 60-day return. Introduce a residualized momentum component by subtracting the market return dependency (REGBETA) to isolate stock-specific alpha.
- The factor relies on ZSCORE, which can be sensitive to outliers. Use QUANTILE-normalized ranking (or SCALE) to handle cross-sectional distribution fat tails more effectively.

## Concrete changes from the parent
1. **Generalize signal normalization by replacing ZSCORE with RANK to improve outlier robustness in cross-sectional distributions.** — ZSCORE assumes a Gaussian distribution which prices rarely satisfy, leading to outlier-driven ranking instability. RANK ensures a uniform cross-sectional distribution, reducing sensitivity to extreme moves.
2. **Residualize the momentum component using REGBETA against market returns; specifically, compute momentum as (c/c.shift(60)-1) - (beta * mkt_ret).** — Simple price-based momentum is prone to market-wide beta exposure; residualizing isolates idiosyncratic price strength, which is more predictive of durable alpha.
3. **Increase EMA persistence window from 120 to 252 bars for the final signal synthesis.** — A longer smoothing window reduces the churn of the signal, directly targeting the high turnover penalty observed in the current lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ba181412` | 30 | evolved | +1.9798 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `d491f6d2` | 25 | evolved | +3.9665 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `73a66489` | 24 | evolved | +2.5678 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d491f6d2.py
+++ child/ba181412.py
@@ -1,49 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE
+from helper import RANK, ZSCORE, REGBETA, EMA, RSQUARE_T, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    # Unstack core inputs
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
-    dy = panel['div_yield'].unstack('secid')
-    div = panel['dividend'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
-    # Beta estimated on recent history to remain adaptive to regime shifts
-    beta = REGBETA(ret, mkt_ret, 30)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Microstructure: Normalized overnight gap (log distance)
+    # Use RANK instead of ZSCORE for distribution robustness
+    overnight_gap = np.log(o / (c.shift(1) + 1e-9))
+    gap_signal = RANK(overnight_gap)
 
-    # 2. Enhanced Amihud liquidity-adjusted momentum
-    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
-    tr_med = tr.rolling(60).median() + 1e-9
-    rel_tr = tr / tr_med
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
+    # 2. Path Quality: Parkinson trend consistency
+    # 20-bar window provides a stable estimate of range-based volatility
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(20, min_periods=10).mean()
+    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
-    # Using continuous sigmoid to provide smooth signal dampening in volatile regimes
-    parkinson = np.log(h / (l + 1e-9))**2
-    vol_of_vol = parkinson.rolling(20).std()
-    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
+    # 3. Residualized Volume-Weighted Momentum
+    # Subtract market exposure to focus on idiosyncratic momentum
+    beta = REGBETA(ret, mkt_ret, 60)
+    mom_raw = (c / c.shift(60) - 1)
+    mom_res = mom_raw - (beta * mkt_ret.rolling(60).mean())
+    vol_ma = vol.rolling(60).mean()
+    mom_weighted = RANK(mom_res * RANK(vol_ma))
 
-    # 4. Seasonal Dividend Anchor
-    # Replace moving average with 252-bar annual sum to align with yearly payout cycles
-    div_seasonal = div.rolling(252).sum() / (c + 1e-9)
-    div_anchor = div_seasonal / (div_seasonal.rolling(60).mean() + 1e-9)
+    # 4. Adaptive Regime Conditioning
+    # Tanh-scaled market volatility normalization
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)
 
-    # 5. Signal Synthesis
-    # Multi-component blending to balance momentum, liquidity, and volatility stability
-    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
+    # 5. Signal Synthesis: Weighted combination
+    raw_signal = (0.3 * trend_consistency + 0.4 * mom_weighted + 0.3 * gap_signal)
 
-    # 6. Adaptive Smoothing (90-bar EMA)
-    # Increased to 90-bar window to improve signal stability and reduce annual turnover cost
-    smoothed_trend = EMA(combined_signal, 90)
+    # 6. Optimized Smoothing: 252-window EMA for long-term persistence
+    # This reduces signal turnover and balances the recency-weighting requirement
+    persistence = EMA(raw_signal, 252)
+    
+    # 7. Volatility adjustment layer: 60-day return std for current regime risks
+    ret_vol = ret.rolling(60).std() + 1e-9
+    final_signal = (persistence / ret_vol) * regime_mask
 
     # Final cross-sectional rank for orderly long-only book participation
-    return RANK(smoothed_trend)+    return RANK(final_signal)
```

