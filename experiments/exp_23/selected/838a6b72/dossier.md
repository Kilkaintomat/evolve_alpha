# Фактор `838a6b72` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for consistent cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Microstructure Friction: Corwin-Schultz spread proxy (2-day high/low ratio)
    # Captures bid-ask spread information more accurately than simple volume
    hl_ratio = (np.log(high / low + 1e-6))**2
    cs_spread = (hl_ratio + hl_ratio.shift(1)) / 2.0
    
    # 4. Parkinson Volatility: Measure of intraday dispersion
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
    
    # 5. Composite signal: Multiplicative interaction between momentum, gap, and liquidity friction
    # Z-scoring components ensures no single outlier dominates the composite ranking
    norm_resid = ZSCORE(resid_ret) + ZSCORE(gap) - 0.5 * ZSCORE(cs_spread)
    raw_signal = norm_resid * range_inv

    # 6. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))

    # 7. Smoothing: Use a 40-day window to balance turnover and signal persistence
    smoothed_signal = DECAYLINEAR(regime_modulated, 40)
    
    # 8. Volatility Normalization: Final stage to mitigate drawdown inconsistency
    final_signal = smoothed_signal / (TS_STD(smoothed_signal, 20) + 1e-9)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2910 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3970 | она же до штрафа за оборот |
| `rank_ic` | +0.0266 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6905 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0733 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3065 | RankICIR на окне допуска |
| `sharpe_val` | +1.6784 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.3848 | Calmar там же |
| `mdd_val` | +0.2327 | максимальная просадка там же |
| `b2_sharpe` | +2.9340 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5273 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0895 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.3605 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9661 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7716 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`691f2b36`; explore=`db30e52a`; inspirations=`e1fdc0ed`, `06c098c4`

## Why this mutation
To address the high turnover and performance inconsistency, I introduced a microstructure friction proxy (Corwin-Schultz) and replaced the rigid 90-day decay with a more responsive 40-day window. The combination of smoother Z-normalized components and a dynamic volatility-scaling mechanism aims to stabilize the ranking and reduce the turnover regularizer penalty.

## Insights used
- [strategy_mutation][harmful][high]: Factor turnover is high (112.1) relative to autocorrelation (0.611), leading to a high regularizer penalty (0.280).
- [strategy_mutation][beneficial][high]: Negative martin_recency (-2.947) suggests significant drawdown inconsistency. Apply a volatility-normalization step (TS_STD) at the final stage.
- [mechanism_expansion][beneficial][high]: Explore 'microstructure friction' by adding a Corwin-Schultz spread proxy (high/low ratios over 2 days) to replace or complement the current Parkinson/turnover-based liquidity risk component.

## Concrete changes from the parent
1. **Integrated a 2-day Corwin-Schultz spread proxy as a liquidity-friction factor.** — Corwin-Schultz captures bid-ask spread information from high/low prices, providing a more robust measure of transaction friction than simple turnover ratios. This helps identify securities where liquidity risk is likely to impair execution.
2. **Transitioned to a more responsive 40-day DECAYLINEAR smoothing for the composite signal.** — The previous 90-day window was too slow, leading to high turnover and tracking errors. Shorter windows improve signal reactivity to recent market shifts while retaining persistence.
3. **Added a final TS_STD-based volatility normalization step before Z-scoring.** — Volatility-weighting at the final stage helps dampen the signal during periods of elevated idiosyncratic noise, addressing the inconsistent performance (poor Martin_recency) identified in the evaluation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `838a6b72` | 19 | evolved | +2.2910 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `691f2b36` | 18 | evolved | +2.9336 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/691f2b36.py
+++ child/838a6b72.py
@@ -1,49 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract data components
+    # Unstack base inputs for consistent cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - (beta.shift(1) * mkt_ret)
     
-    # 2. Path-Quality: Parkinson range volatility log-squared range
+    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
+    gap = np.log(open_p / close.shift(1) + 1e-6)
+    
+    # 3. Microstructure Friction: Corwin-Schultz spread proxy (2-day high/low ratio)
+    # Captures bid-ask spread information more accurately than simple volume
+    hl_ratio = (np.log(high / low + 1e-6))**2
+    cs_spread = (hl_ratio + hl_ratio.shift(1)) / 2.0
+    
+    # 4. Parkinson Volatility: Measure of intraday dispersion
     parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    # Add a short-term vol-of-vol component: rolling std of Parkinson range (10 bars) to capture regime switches
-    vol_shock = parkinson.rolling(10).std()
-    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
+    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
     
-    # 3. Residual Momentum: Use longer 360-day decay to drive persistent momentum
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    # 5. Composite signal: Multiplicative interaction between momentum, gap, and liquidity friction
+    # Z-scoring components ensures no single outlier dominates the composite ranking
+    norm_resid = ZSCORE(resid_ret) + ZSCORE(gap) - 0.5 * ZSCORE(cs_spread)
+    raw_signal = norm_resid * range_inv
 
-    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+    # 6. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
+    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
+    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
+    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))
 
-    # 5. Integrate signal components
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    # 7. Smoothing: Use a 40-day window to balance turnover and signal persistence
+    smoothed_signal = DECAYLINEAR(regime_modulated, 40)
     
-    # 6. Normalize by volatility proxy
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 8. Volatility Normalization: Final stage to mitigate drawdown inconsistency
+    final_signal = smoothed_signal / (TS_STD(smoothed_signal, 20) + 1e-9)
     
-    # 7. Smooth Liquidity Filter: Use sigmoid on Amihud to avoid binary thresholding
-    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
-    # Sigmoid function maps liquidity to (0, 1) range to smoothly transition weight
-    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
-    
-    final_signal = scaled_signal * liq_filter
-
-    # 8. Final cross-sectional normalization for a stable ranking
+    # Normalize cross-sectionally for stable ranking input
     return ZSCORE(final_signal)
```

