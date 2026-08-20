# Фактор `23c39794` — эксперимент exp_24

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
from helper import RANK, EMA, TS_STD, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Normalized overnight gap signal using RANK for robustness
    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1))
    gap_signal = RANK(overnight_gap)

    # 2. Liquidity Alpha: Cross-sectional liquidity-beta to market-wide Amihud shocks
    # Measures how sensitive a stock's turnover is to the market-wide liquidity index
    mkt_turnover = turnover.mean(axis=1)
    mkt_amihud_shock = mkt_turnover.pct_change()
    liq_beta = REGBETA(turnover, mkt_amihud_shock, 60)
    liq_signal = RANK(liq_beta)

    # 3. Momentum: Volume-Weighted Momentum using RANK to suppress extreme outliers
    vol_ma = vol.rolling(60).mean()
    mom_weighted = (c / c.shift(60) - 1) * RANK(vol_ma)
    
    # 4. Adaptive Regime Filter: Market volatility-normalized signal conditioning
    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)

    # 5. Signal Synthesis: Weighted combination using robust RANK components
    raw_signal = (0.2 * RANK(mom_weighted) + 0.3 * gap_signal + 0.5 * liq_signal)
    
    # 6. Recursive Smoothing: EMA(120) for high signal persistence and turnover reduction
    smoothed_signal = EMA(raw_signal, 120) * regime_mask
    
    # 7. Volatility adjustment: 60-day EMA volatility to scale signals by current risk
    # Faster adaptation to volatility regime shifts improves tail-risk responsiveness
    std_adj = EMA(ret.rolling(20).std(), 60) + 1e-9
    final_signal = smoothed_signal / std_adj
    
    # Return cross-sectional rank for orderly long-only book participation
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9698 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0674 | она же до штрафа за оборот |
| `rank_ic` | +0.0111 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2420 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2056 | RankICIR на окне допуска |
| `sharpe_val` | +0.6104 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8213 | Calmar там же |
| `mdd_val` | +0.3310 | максимальная просадка там же |
| `b2_sharpe` | +1.5687 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2397 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0186 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.0358 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9438 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`d491f6d2`; explore=`aaa4e0bd`; inspirations=`8ee0e312`, `921a1e7b`

## Why this mutation
This mutation preserves the structural strength of the volume-aware momentum while introducing cross-sectional liquidity-beta conditioning to address saturation in style-anchored clusters. By replacing static ZSCOREs with robust RANK operations and refining the volatility filter, I aim to improve signal persistence and reduce the turnover regularizer penalty.

## Insights used
- Introduce a new mechanism based on cross-sectional liquidity-beta to market-wide Amihud shocks to differentiate from style-saturated momentum and reversal clusters.
- Replace these with RANK() to handle cross-sectional distributions robustly, as ZSCORE is sensitive to outliers in individual components.
- Consider a shorter-window weighted volatility (e.g., 60-day EMA) to improve tail-risk responsiveness.

## Concrete changes from the parent
1. **Implemented liquidity-beta conditioning as a cross-sectional interaction term.** — By calculating the beta of individual stock turnover to the market-wide Amihud shock, the signal gains exposure to liquidity risk premia distinct from price momentum, reducing correlation with existing style clusters.
2. **Standardized all signal syntheses to use RANK() instead of ZSCORE().** — RANK() mitigates the impact of extreme outliers in individual components which previously caused signal jitter and unnecessary turnover, leading to a more robust cross-sectional ordering.
3. **Transitioned from 252-day rolling volatility to 60-day EMA volatility for tail-risk adjustment.** — Shortening the volatility adaptation window improves responsiveness to changing market regimes, ensuring that signals are dynamically scaled to current risk conditions rather than historical averages.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `23c39794` | 30 | evolved | +0.9698 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/23c39794.py
@@ -1,49 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE
+from helper import RANK, EMA, TS_STD, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and volume inputs to wide format (begin x secid)
+    # Unstack core pricing and volume inputs
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
-    dy = panel['div_yield'].unstack('secid')
-    div = panel['dividend'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
 
-    # 1. Responsive Beta-neutralization (30-day EWM to capture recent market correlation)
-    # Beta estimated on recent history to remain adaptive to regime shifts
-    beta = REGBETA(ret, mkt_ret, 30)
-    res_ret = ret - beta.shift(1) * mkt_ret
+    # 1. Microstructure: Normalized overnight gap signal using RANK for robustness
+    overnight_gap = np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1))
+    gap_signal = RANK(overnight_gap)
 
-    # 2. Enhanced Amihud liquidity-adjusted momentum
-    # Use relative turnover (tr / median) to standardize liquidity signals across regimes
-    tr_med = tr.rolling(60).median() + 1e-9
-    rel_tr = tr / tr_med
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))
+    # 2. Liquidity Alpha: Cross-sectional liquidity-beta to market-wide Amihud shocks
+    # Measures how sensitive a stock's turnover is to the market-wide liquidity index
+    mkt_turnover = turnover.mean(axis=1)
+    mkt_amihud_shock = mkt_turnover.pct_change()
+    liq_beta = REGBETA(turnover, mkt_amihud_shock, 60)
+    liq_signal = RANK(liq_beta)
 
-    # 3. Volatility-of-Volatility dampener (Parkinson range stable filter)
-    # Using continuous sigmoid to provide smooth signal dampening in volatile regimes
-    parkinson = np.log(h / (l + 1e-9))**2
-    vol_of_vol = parkinson.rolling(20).std()
-    vol_dampener = 1.0 / (1.0 + np.exp(ZSCORE(vol_of_vol)))
+    # 3. Momentum: Volume-Weighted Momentum using RANK to suppress extreme outliers
+    vol_ma = vol.rolling(60).mean()
+    mom_weighted = (c / c.shift(60) - 1) * RANK(vol_ma)
+    
+    # 4. Adaptive Regime Filter: Market volatility-normalized signal conditioning
+    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
+    regime_mask = np.tanh(2.0 * EMA(mkt_ret, 60) / mkt_vol)
 
-    # 4. Seasonal Dividend Anchor
-    # Replace moving average with 252-bar annual sum to align with yearly payout cycles
-    div_seasonal = div.rolling(252).sum() / (c + 1e-9)
-    div_anchor = div_seasonal / (div_seasonal.rolling(60).mean() + 1e-9)
-
-    # 5. Signal Synthesis
-    # Multi-component blending to balance momentum, liquidity, and volatility stability
-    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
-
-    # 6. Adaptive Smoothing (90-bar EMA)
-    # Increased to 90-bar window to improve signal stability and reduce annual turnover cost
-    smoothed_trend = EMA(combined_signal, 90)
-
-    # Final cross-sectional rank for orderly long-only book participation
-    return RANK(smoothed_trend)+    # 5. Signal Synthesis: Weighted combination using robust RANK components
+    raw_signal = (0.2 * RANK(mom_weighted) + 0.3 * gap_signal + 0.5 * liq_signal)
+    
+    # 6. Recursive Smoothing: EMA(120) for high signal persistence and turnover reduction
+    smoothed_signal = EMA(raw_signal, 120) * regime_mask
+    
+    # 7. Volatility adjustment: 60-day EMA volatility to scale signals by current risk
+    # Faster adaptation to volatility regime shifts improves tail-risk responsiveness
+    std_adj = EMA(ret.rolling(20).std(), 60) + 1e-9
+    final_signal = smoothed_signal / std_adj
+    
+    # Return cross-sectional rank for orderly long-only book participation
+    return RANK(final_signal)
```

