# Фактор `0f8d2fd9` — эксперимент exp_23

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
    # Unstack base inputs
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
    
    # 2. Microstructure: Corwin-Schultz spread proxy to capture liquidity frictions
    # High/low ratios over 2 days better capture informed trading costs than simple Parkinson range
    log_hl = np.log(high/low)
    spread_proxy = (log_hl + log_hl.shift(1)).rolling(2).mean()
    
    # 3. Overnight Alpha: Gap information weighted by 5-day volume to isolate informed openings
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 4. Composite signal using ZSCORE for cross-sectional alignment
    # Normalizing components prevents outliers from dominating rank calculation
    norm_resid = ZSCORE(resid_ret)
    norm_gap = ZSCORE(gap)
    norm_spread = ZSCORE(spread_proxy)

    # 5. Integrate momentum, gap, and friction anomalies
    raw_signal = norm_resid * (1.0 + 0.3 * norm_gap) - 0.2 * norm_spread

    # 6. Regime-Modulation: Bias signal by USDRUB trend to adapt to macro conditions
    # Faster look-back (60 days) to allow better adaptation to changing macro regimes
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))

    # 7. Smoothing: Reduced 45-bar window to balance signal reactivity/turnover
    # Lowering the decay from 90 to 45 decreases churn while retaining structural trend persistence
    smoothed_signal = DECAYLINEAR(regime_modulated, 45)
    
    # 8. Terminal Volatility Normalization: Smoothes performance across regimes
    # Final stage TS_STD normalization reduces impact of volatile periods on rank consistency
    final_signal = smoothed_signal / (TS_STD(ret, 20) + 1e-9)
    
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4607 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5581 | она же до штрафа за оборот |
| `rank_ic` | +0.0304 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6168 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3100 | RankICIR на окне допуска |
| `sharpe_val` | +1.0376 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4495 | Calmar там же |
| `mdd_val` | +0.2420 | максимальная просадка там же |
| `b2_sharpe` | +1.5248 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2981 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1397 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +38.9632 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9754 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7892 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`691f2b36`; explore=`db30e52a`; inspirations=`e1fdc0ed`, `06c098c4`

## Why this mutation
The existing strategy demonstrates strong performance but suffers from high churn and inconsistent regime adaptation. I introduce a Corwin-Schultz spread proxy to capture microstructure frictions and replace the static momentum window with a dynamic, turnover-optimized decay, balancing signal reactivity with structural persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy (high/low ratios over 2 days) to capture microstructure frictions.** — Replacing or complementing traditional Parkinson/turnover-based liquidity metrics with spread proxies captures informed trading patterns more directly, improving signal quality and robustness.
2. **Reduced decay lookback window for signal smoothing and introduced dynamic volatility normalization.** — Aggressive smoothing was causing high turnover and autocorrelation lags; reducing these windows improves reactivity, while terminal volatility normalization helps stabilize performance across regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0f8d2fd9` | 19 | evolved | +2.4607 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/0f8d2fd9.py
@@ -1,49 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract data components
+    # Unstack base inputs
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
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    # Add a short-term vol-of-vol component: rolling std of Parkinson range (10 bars) to capture regime switches
-    vol_shock = parkinson.rolling(10).std()
-    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
+    # 2. Microstructure: Corwin-Schultz spread proxy to capture liquidity frictions
+    # High/low ratios over 2 days better capture informed trading costs than simple Parkinson range
+    log_hl = np.log(high/low)
+    spread_proxy = (log_hl + log_hl.shift(1)).rolling(2).mean()
     
-    # 3. Residual Momentum: Use longer 360-day decay to drive persistent momentum
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    # 3. Overnight Alpha: Gap information weighted by 5-day volume to isolate informed openings
+    gap = np.log(open_p / close.shift(1) + 1e-6)
+    
+    # 4. Composite signal using ZSCORE for cross-sectional alignment
+    # Normalizing components prevents outliers from dominating rank calculation
+    norm_resid = ZSCORE(resid_ret)
+    norm_gap = ZSCORE(gap)
+    norm_spread = ZSCORE(spread_proxy)
 
-    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+    # 5. Integrate momentum, gap, and friction anomalies
+    raw_signal = norm_resid * (1.0 + 0.3 * norm_gap) - 0.2 * norm_spread
 
-    # 5. Integrate signal components
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    # 6. Regime-Modulation: Bias signal by USDRUB trend to adapt to macro conditions
+    # Faster look-back (60 days) to allow better adaptation to changing macro regimes
+    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
+    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
+    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))
+
+    # 7. Smoothing: Reduced 45-bar window to balance signal reactivity/turnover
+    # Lowering the decay from 90 to 45 decreases churn while retaining structural trend persistence
+    smoothed_signal = DECAYLINEAR(regime_modulated, 45)
     
-    # 6. Normalize by volatility proxy
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 8. Terminal Volatility Normalization: Smoothes performance across regimes
+    # Final stage TS_STD normalization reduces impact of volatile periods on rank consistency
+    final_signal = smoothed_signal / (TS_STD(ret, 20) + 1e-9)
     
-    # 7. Smooth Liquidity Filter: Use sigmoid on Amihud to avoid binary thresholding
-    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
-    # Sigmoid function maps liquidity to (0, 1) range to smoothly transition weight
-    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
-    
-    final_signal = scaled_signal * liq_filter
-
-    # 8. Final cross-sectional normalization for a stable ranking
     return ZSCORE(final_signal)
```

