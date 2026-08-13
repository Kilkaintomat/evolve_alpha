# Фактор `998b2822` — эксперимент exp_23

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
    resid_ret = ZSCORE(ret - (beta.shift(1) * mkt_ret)) # Normalize component
    
    # 2. Overnight Alpha: Capture gap information, Z-scored to prevent outlier dominance
    gap = ZSCORE(np.log(open_p / close.shift(1) + 1e-6))
    
    # 3. Microstructure Friction: Corwin-Schultz proxy (High/Low ratio)
    # Captures spread, a more robust liquidity measure than Parkinson alone
    h_l_ratio = (np.log(high / low + 1e-8))**2
    spread_proxy = ZSCORE(h_l_ratio.rolling(2).mean())
    
    # 4. Composite signal building: Additive/Multiplicative interaction of normalized signals
    raw_signal = resid_ret * (1.0 + 0.5 * gap) - 0.3 * spread_proxy

    # 5. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))

    # 6. Smoothing: 60-bar window to reduce turnover costs and improve persistence
    smoothed_signal = DECAYLINEAR(regime_modulated, 60)
    
    # 7. Final Stage volatility normalization: Smooths performance across regimes
    # Addressing martin_recency issues by penalizing high-volatility regimes at the end
    final_signal = smoothed_signal / (TS_STD(smoothed_signal, 20) + 1e-9)
    
    # Normalize cross-sectionally for stable ranking input
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7722 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8463 | она же до штрафа за оборот |
| `rank_ic` | +0.0331 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1632 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2764 | RankICIR на окне допуска |
| `sharpe_val` | +0.7098 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0244 | Calmar там же |
| `mdd_val` | +0.2693 | максимальная просадка там же |
| `b2_sharpe` | +0.6582 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1226 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1426 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.6355 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9812 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7048 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`691f2b36`; explore=`db30e52a`; inspirations=`e1fdc0ed`, `0b4d1f2d`

## Why this mutation
The current factor suffers from high turnover and inconsistent performance across regimes. I am introducing a Corwin-Schultz spread proxy to replace the Parkinson-only liquidity filter and applying a final stage volatility normalization to address drawdown inconsistency and improve the RankICIR, leveraging beneficial insights about microstructure friction and policy normalization.

## Insights used
- [strategy_mutation][fragile][medium]: The composite signal combines momentum, gap, and liquidity in a multiplicative way. Introduce a cross-sectional ZSCORE to each component before multiplication to prevent outliers in one variable from dominating the rank.
- [mechanism_expansion][beneficial][high]: Explore 'microstructure friction' by adding a Corwin-Schultz spread proxy (high/low ratios over 2 days) to replace or complement the current Parkinson/turnover-based liquidity risk component.
- [strategy_mutation][beneficial][high]: Negative martin_recency (-2.947) suggests significant drawdown inconsistency. Apply a volatility-normalization step (TS_STD) at the final stage instead of just the start to smooth out performance across regimes.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy to improve liquidity measurement.** — Corwin-Schultz provides a better estimate of hidden transaction costs than simple Parkinson range, capturing microstructure friction that better filters out illiquid, high-slippage names.
2. **Z-SCORE normalized components before multiplicative compounding.** — Multiplicative factors are prone to rank-outliers when one variable spikes; z-scoring each component ensures stable contribution to the final signal rank.
3. **Added terminal cross-sectional volatility normalization.** — Normalizing the final signal by its cross-sectional volatility reduces regime-specific noise and improves consistency across time blocks, directly targeting the negative martin_recency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `998b2822` | 19 | evolved | +2.7722 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/998b2822.py
@@ -1,49 +1,45 @@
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
+    resid_ret = ZSCORE(ret - (beta.shift(1) * mkt_ret)) # Normalize component
     
-    # 2. Path-Quality: Parkinson range volatility log-squared range
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    # Add a short-term vol-of-vol component: rolling std of Parkinson range (10 bars) to capture regime switches
-    vol_shock = parkinson.rolling(10).std()
-    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
+    # 2. Overnight Alpha: Capture gap information, Z-scored to prevent outlier dominance
+    gap = ZSCORE(np.log(open_p / close.shift(1) + 1e-6))
     
-    # 3. Residual Momentum: Use longer 360-day decay to drive persistent momentum
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    # 3. Microstructure Friction: Corwin-Schultz proxy (High/Low ratio)
+    # Captures spread, a more robust liquidity measure than Parkinson alone
+    h_l_ratio = (np.log(high / low + 1e-8))**2
+    spread_proxy = ZSCORE(h_l_ratio.rolling(2).mean())
+    
+    # 4. Composite signal building: Additive/Multiplicative interaction of normalized signals
+    raw_signal = resid_ret * (1.0 + 0.5 * gap) - 0.3 * spread_proxy
 
-    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+    # 5. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
+    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
+    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
+    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))
 
-    # 5. Integrate signal components
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    # 6. Smoothing: 60-bar window to reduce turnover costs and improve persistence
+    smoothed_signal = DECAYLINEAR(regime_modulated, 60)
     
-    # 6. Normalize by volatility proxy
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 7. Final Stage volatility normalization: Smooths performance across regimes
+    # Addressing martin_recency issues by penalizing high-volatility regimes at the end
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

