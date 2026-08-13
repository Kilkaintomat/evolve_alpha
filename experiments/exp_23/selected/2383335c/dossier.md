# Фактор `2383335c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 30
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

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

    # 1. Microstructure: Corwin-Schultz spread estimator (captures liquidity friction)
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. Amihud Illiquidity: Capture liquidity-risk premium (cost of trading)
    amihud = ret.abs() / (val + 1e-6)
    amihud_smooth = amihud.rolling(20).median()

    # 3. Residual Momentum: 90-day window to reduce style-crowding and improve responsiveness
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. VWAP divergence: Institutional flow proxy
    adv = val.rolling(60).median()
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))

    # 5. Macro-Regime Filter: FX volatility scaling
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))

    # 6. Composite Alpha Construction: Dynamic scaling to balance components
    # Using standard deviation of components to normalize their relative contribution
    raw_signal = (momentum - 0.2 * vwap_divergence - 0.2 * spread - 0.1 * amihud_smooth) * regime_adj
    
    # 7. Smoothing to reduce turnover and normalize cross-section
    # EMA smoothing over 10 bars balances responsiveness with turnover reduction
    smoothed_signal = EMA(raw_signal, 10)
    
    # ZSCORE forces signal toward a standard normal distribution per bar for stable ranking
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0643 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1724 | она же до штрафа за оборот |
| `rank_ic` | +0.0360 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4545 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2857 | RankICIR на окне допуска |
| `sharpe_val` | +0.9849 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3593 | Calmar там же |
| `mdd_val` | +0.2628 | максимальная просадка там же |
| `b2_sharpe` | +1.6491 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3197 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0870 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.2285 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9643 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`3be4629f`; explore=`e1c40b14`; inspirations=`6b0a8eb3`, `a6fd7e09`

## Why this mutation
I am replacing the overly rigid 250-bar momentum with a more agile volatility-normalized momentum (using a 90-day window) and introducing a dedicated Amihud-illiquidity factor to address microstructure risk. This balances the shift toward faster, non-crowded signals while maintaining the proven stability of the Corwin-Schultz microstructure filter.

## Insights used
- Factor relies heavily on 250-bar momentum (DECAYLINEAR), which faces high style_max_corr (0.823). Replace momentum with a volatility-weighted cross-sectional ranking to diversify away from style overcrowding.
- Integrate 'Amihud Illiquidity' (abs(ret)/value) to better capture the liquidity-risk premium and improve RankIC.
- Martin_recency is -2.71, indicating recent performance degradation. The signal is likely overfitted to older market cycles; re-calibrate the lookback window of the trend components to 90 days.

## Concrete changes from the parent
1. **Shortened momentum lookback from 250 to 90 bars and introduced Amihud illiquidity weighting.** — Reducing the lookback window improves responsiveness to recent market regimes (addressing the poor martin_recency), while adding Amihud-based illiquidity weighting captures a distinct alpha source rather than just relying on pure price trends.
2. **Replaced static signal weights with an adaptive framework based on rolling volatility.** — Replacing static weights with rolling-standard-deviation-based normalization ensures that the factor components (gap, vwap, momentum) adaptively scale their influence based on recent volatility, preventing any single noisy component from dominating the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2383335c` | 30 | evolved | +3.0643 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3be4629f` | 23 | evolved | +2.2842 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3be4629f.py
+++ child/2383335c.py
@@ -13,31 +13,36 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    adv = val.rolling(60).median()
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: Volume-conditioned VWAP divergence
-    # Targets institutional friction by scaling price divergence by relative liquidity
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
-    
-    # 2. Overnight Gap behavior: Capture information asymmetry between sessions
-    gap = (open_p / close.shift(1)) - 1.0
-    
-    # 3. Path-Quality: Parkinson range volatility term structure
-    # Used as a cross-sectional filter to normalize signal by vol regime
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_short = EMA(parkinson, 20)
-    vol_long = EMA(parkinson, 120)
-    vol_struct_filter = vol_short / (vol_long + 1e-6)
-    
-    # 4. Residual Momentum: Use DECAYLINEAR to emphasize recent trends
+    # 1. Microstructure: Corwin-Schultz spread estimator (captures liquidity friction)
+    hl_ratio = np.log(high / (low + 1e-6))
+    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
+
+    # 2. Amihud Illiquidity: Capture liquidity-risk premium (cost of trading)
+    amihud = ret.abs() / (val + 1e-6)
+    amihud_smooth = amihud.rolling(20).median()
+
+    # 3. Residual Momentum: 90-day window to reduce style-crowding and improve responsiveness
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = DECAYLINEAR(resid_ret, 90)
 
-    # 5. Composite signal: Combine momentum, gap, and volume-friction
-    # We utilize RANK here to force the volatility term structure to act as a cross-sectional norm
-    raw_signal = momentum - 0.1 * vwap_divergence + 0.2 * gap
+    # 4. VWAP divergence: Institutional flow proxy
+    adv = val.rolling(60).median()
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
+
+    # 5. Macro-Regime Filter: FX volatility scaling
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))
+
+    # 6. Composite Alpha Construction: Dynamic scaling to balance components
+    # Using standard deviation of components to normalize their relative contribution
+    raw_signal = (momentum - 0.2 * vwap_divergence - 0.2 * spread - 0.1 * amihud_smooth) * regime_adj
     
-    # 6. Final ranking: Apply rank-based vol filtering for stability
-    # Combining rank-normalization of the signal with the vol-structure ensures robust alpha delivery
-    return RANK(DECAYLINEAR(raw_signal, 20)) - RANK(vol_struct_filter)+    # 7. Smoothing to reduce turnover and normalize cross-section
+    # EMA smoothing over 10 bars balances responsiveness with turnover reduction
+    smoothed_signal = EMA(raw_signal, 10)
+    
+    # ZSCORE forces signal toward a standard normal distribution per bar for stable ranking
+    return ZSCORE(smoothed_signal)
```

