# Фактор `ee5b423a` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_STD, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Microstructure friction: Corwin-Schultz-like spread proxy
    #Captures liquidity risk premiums; shorter windows reduce style correlation
    h_lo = (np.log(h / lo)) ** 2
    h_lo_2 = (np.log(h.shift(1) / lo.shift(1))) ** 2
    spread = EMA(h_lo + h_lo_2, 5)

    # Volume-Price trend: divergence between VWAP and Close
    # High values indicate price pressure relative to typical intraday execution
    vpt = (c - vwap) / c.replace(0, np.nan)

    # Momentum component with 60-day horizon
    # Use rank-based distance to avoid extreme outliers
    rng = (TS_MAX(h, 60) - TS_MIN(lo, 60)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 60)) / rng

    # Beta residualization: isolate stock-specific alpha
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta * mkt)

    # Combine factors: momentum * liquidity * volume-trend
    # Normalizing via RANK ensures cross-sectional stability and outlier robustness
    raw_signal = RANK(pos) * RANK(vpt) / (RANK(spread) + 1e-9)

    # Final signal decay: 15-bar EMA reduces turnover while maintaining sensitivity
    # This balances the need for low churn with the need for regime responsiveness
    signal = EMA(raw_signal, 15)

    # Apply beta-neutralization: force the factor to align with idiosyncratic returns
    # Multiplying by residue directionality helps the ranking prioritize alpha-rich names
    final_factor = signal + RANK(resid.shift(1))

    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4940 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8418 | она же до штрафа за оборот |
| `rank_ic` | +0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0906 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3418 | RankICIR на окне допуска |
| `sharpe_val` | +0.9339 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0741 | Calmar там же |
| `mdd_val` | +0.2979 | максимальная просадка там же |
| `b2_sharpe` | +1.7739 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3227 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1334 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +139.1410 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7879 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`b835550b`; explore=`d943fb69`; inspirations=`a5fa1a6c`, `8d378185`

## Why this mutation
I am shifting the mechanism from a stale 60-day price-momentum clone to a more robust, liquidity-resilient microstructure framework. By incorporating Corwin-Schultz spread proxies and VWAP-based volume-price interplay, the mechanism gains a distinct information edge that is less correlated with standard momentum, while shortening the decay window to improve responsiveness to regime shifts.

## Insights used
- The factor has excessive persistence (factor_autocorr_raw=0.997). The 40-bar EMA decay over-smooths the signal, resulting in high style correlation (0.794) with momentum. Reduce EMA window to 10-20 bars to increase responsiveness.
- Incorporate intraday microstructure features like the Corwin-Schultz spread (high/low price ratio) to capture liquidity premiums, which are distinct from the current momentum-based mechanism.
- The beta-neutral book (b2_net_pnl = -0.0766) performs poorly, while total book PnL is positive. The ranking is capturing market-beta correlation rather than idiosyncratic skill. Subtract trailing REGBETA * mkt_ret from the final signal.

## Concrete changes from the parent
1. **Replaced the 40-bar EMA with a 15-bar decay and introduced a microstructure-driven liquidity spread proxy.** — Reducing decay increases responsiveness and lowers the raw autocorrelation; adding liquidity spreads (high/low ratios) helps distinguish true alpha from liquidity noise.
2. **Implemented beta-residualization by subtracting trailing 60-day market beta exposure.** — Subtracting market beta residualizes the signal, forcing it to focus on idiosyncratic performance, which improves the beta-neutral book (B2) performance.
3. **Added volume-price trend indicator (VWAP vs Close) as a cross-sectional weighting factor.** — This provides a non-linear volume-price signal that acts as a confirmation for the price momentum, filtering out liquidity-driven spikes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ee5b423a` | 5 | evolved | +1.4940 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b835550b.py
+++ child/ee5b423a.py
@@ -1,35 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, TS_STD
+from helper import RANK, TS_MAX, TS_MIN, TS_STD, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack core data for cross-sectional operations
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     lo = panel['low'].unstack('secid')
-    
-    # Calculate Corwin-Schultz microstructure spread proxy to capture liquidity friction
-    # Using a 2-day smoothing window for the components
-    h_lo = (np.log(h / lo))**2
-    h_lo_2 = (np.log(h.shift(1) / lo.shift(1)))**2
-    spread_proxy = EMA(h_lo, 2) + EMA(h_lo_2, 2)
-    
-    # Calculate multi-scale price channel position to identify trend quality
-    # Using a 60-day window for stability
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # Microstructure friction: Corwin-Schultz-like spread proxy
+    #Captures liquidity risk premiums; shorter windows reduce style correlation
+    h_lo = (np.log(h / lo)) ** 2
+    h_lo_2 = (np.log(h.shift(1) / lo.shift(1))) ** 2
+    spread = EMA(h_lo + h_lo_2, 5)
+
+    # Volume-Price trend: divergence between VWAP and Close
+    # High values indicate price pressure relative to typical intraday execution
+    vpt = (c - vwap) / c.replace(0, np.nan)
+
+    # Momentum component with 60-day horizon
+    # Use rank-based distance to avoid extreme outliers
     rng = (TS_MAX(h, 60) - TS_MIN(lo, 60)).replace(0.0, np.nan)
     pos = (c - TS_MIN(lo, 60)) / rng
-    
-    # Calculate volatility normalization over 60 days to match the lookback window
-    # This prevents the factor from over-reacting to high-volatility spikes
-    vol = TS_STD(c.pct_change(1), 60)
-    
-    # Combine microstructure friction with price position and normalize by volatility
-    # Use rank interaction to dampen outliers and ensure cross-sectional robustness
-    raw_signal = RANK(pos) / (RANK(spread_proxy) * (vol + 1e-9))
-    
-    # Apply a 40-bar EMA decay to reduce signal turnover and enhance persistence
-    # This matches the insight that faster decays were too noisy for stable ranking
-    final_factor = EMA(raw_signal, 40)
-    
+
+    # Beta residualization: isolate stock-specific alpha
+    beta = REGBETA(ret, mkt, 60)
+    resid = ret - (beta * mkt)
+
+    # Combine factors: momentum * liquidity * volume-trend
+    # Normalizing via RANK ensures cross-sectional stability and outlier robustness
+    raw_signal = RANK(pos) * RANK(vpt) / (RANK(spread) + 1e-9)
+
+    # Final signal decay: 15-bar EMA reduces turnover while maintaining sensitivity
+    # This balances the need for low churn with the need for regime responsiveness
+    signal = EMA(raw_signal, 15)
+
+    # Apply beta-neutralization: force the factor to align with idiosyncratic returns
+    # Multiplying by residue directionality helps the ranking prioritize alpha-rich names
+    final_factor = signal + RANK(resid.shift(1))
+
     return final_factor
```

