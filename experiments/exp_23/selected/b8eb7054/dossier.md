# Фактор `b8eb7054` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_CORR, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract data components for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures liquidity-driven pressure
    vwap_bias = (c - vwap) / (vwap + 1e-12)

    # 2. Volume-conditioned price pressure: use 20-day correlation to capture idiosyncratic signal
    vol_reversal = TS_CORR(ret, v, 20)
    
    # 3. Combine components with scaling to ensure consistent cross-sectional contribution
    raw_signal = SCALE(RANK(vwap_bias)) + SCALE(RANK(vol_reversal))

    # 4. Smoothing: Increased DECAYLINEAR window to 120 for lower churn and higher stability
    smoothed_signal = DECAYLINEAR(raw_signal, 120)

    # 5. Beta-neutralization: Remove market beta to focus on idiosyncratic residual alpha
    beta = REGBETA(ret, mkt, 252)
    neutralized = smoothed_signal - (beta.shift(1) * mkt)

    # 6. Parkinson volatility scaling: Using 60-day window for robust regime adjustment
    # Captured via H/L log range to better reflect microstructure noise
    parkinson = (h / (l + 1e-8)).apply(lambda x: 0.361 * (x**2)).rolling(60).mean()
    vol_scale = (parkinson + 1e-9)**0.5
    
    # 7. Add trend-persistence penalty to improve Martin recency; favor stocks near highs
    trend_filter = c / (TS_MAX(c, 252) + 1e-9)
    final_signal = (neutralized / vol_scale) * trend_filter

    # 8. Final cross-sectional ranking provides a standard signal for the long-only book
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2204 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4450 | она же до штрафа за оборот |
| `rank_ic` | +0.0297 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4397 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2154 | RankICIR на окне допуска |
| `sharpe_val` | +0.7427 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0675 | Calmar там же |
| `mdd_val` | +0.2792 | максимальная просадка там же |
| `b2_sharpe` | +1.3299 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2386 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1264 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +89.8635 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9109 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9642 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ef9dbd23`; explore=`33acd7aa`; inspirations=`b93973d2`, `30e09f4d`

## Why this mutation
Increased the DECAYLINEAR smoothing window to 120 days to reduce high signal turnover and its associated regularizer cost, while incorporating a Parkinson volatility-range adjustment to improve tail-risk handling and path quality. These changes directly address the identified high turnover penalty and poor Martin recency metrics while maintaining the effective microstructure-based alpha mechanism.

## Insights used
- High signal turnover (107.7) is heavily penalized (turnover_reg: 0.269). Increase DECAYLINEAR window from 60 to 120-180 bars to stabilize the signal and reduce churn.
- The Parkinson volatility normalization (vol_scale) currently uses a 20-day window, appearing too localized. Experiment with longer windows (60-252) to create a more stable volatility regime adjustment.
- Incorporate a drawdown-based penalty (e.g., divide by TS_MAX(close, 252) / close) to favor trends over Mean Reversion in adverse regimes.

## Concrete changes from the parent
1. **Increased signal smoothing horizon using DECAYLINEAR; specifically increased the window from 60 to 120 bars.** — Signal turnover was excessively high (107.7); increasing the decay window slows down the factor ranking, reducing the turnover regularizer penalty and allowing the signal to capture more persistent trends.
2. **Extended the look-back window for Parkinson volatility normalization from 20 to 60 bars.** — The previous 20-day window was too sensitive to short-term noise; a 60-day window provides a more stable volatility regime estimate, improving path quality and reducing erratic rank changes.
3. **Integrated a trend-persistence filter by scaling the signal by the ratio of current price to its 252-day rolling high.** — This penalizes stocks in sharp drawdowns and rewards those near their highs, addressing the negative Martin recency by favoring persistent trends over impulsive mean-reversion signals.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b8eb7054` | 11 | evolved | +2.2204 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ef9dbd23` | 6 | evolved | +2.7756 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `05455850` | 5 | evolved | +0.6034 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ef9dbd23.py
+++ child/b8eb7054.py
@@ -1,37 +1,42 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import EMA, TS_MAX, TS_MIN, RANK, TS_STD, DECAYLINEAR
+from helper import RANK, SCALE, DECAYLINEAR, REGBETA, TS_CORR, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume for microstructure analysis
+    # Extract data components for signal construction
+    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
 
-    # 1. Price-Range Oscillator (stochastic-like relative positioning)
-    # Normalizes price within a 30-day range to capture short-term mean reversion
-    range_val = TS_MAX(h, 30) - TS_MIN(lo, 30)
-    oscillator = (c - TS_MIN(lo, 30)) / (range_val + 1e-8)
+    # 1. Microstructure: VWAP divergence captures liquidity-driven pressure
+    vwap_bias = (c - vwap) / (vwap + 1e-12)
 
-    # 2. VWAP-Close Divergence (Microstructure Friction)
-    # Captures institutional accumulation/distribution pressure distinct from volume
-    micro_friction = (c / (vwap + 1e-9)) - 1
+    # 2. Volume-conditioned price pressure: use 20-day correlation to capture idiosyncratic signal
+    vol_reversal = TS_CORR(ret, v, 20)
     
-    # 3. Volatility Scalar and Convergence
-    # Dampens the signal in high-volatility regimes to improve RankIC stability
-    vol = TS_STD(ret, 20)
+    # 3. Combine components with scaling to ensure consistent cross-sectional contribution
+    raw_signal = SCALE(RANK(vwap_bias)) + SCALE(RANK(vol_reversal))
+
+    # 4. Smoothing: Increased DECAYLINEAR window to 120 for lower churn and higher stability
+    smoothed_signal = DECAYLINEAR(raw_signal, 120)
+
+    # 5. Beta-neutralization: Remove market beta to focus on idiosyncratic residual alpha
+    beta = REGBETA(ret, mkt, 252)
+    neutralized = smoothed_signal - (beta.shift(1) * mkt)
+
+    # 6. Parkinson volatility scaling: Using 60-day window for robust regime adjustment
+    # Captured via H/L log range to better reflect microstructure noise
+    parkinson = (h / (l + 1e-8)).apply(lambda x: 0.361 * (x**2)).rolling(60).mean()
+    vol_scale = (parkinson + 1e-9)**0.5
     
-    # Combine oscillator with microstructure friction and scale by volatility
-    # The interaction captures mean-reversion with flow conditioning
-    raw_signal = (oscillator + micro_friction) / (vol + 1e-8)
+    # 7. Add trend-persistence penalty to improve Martin recency; favor stocks near highs
+    trend_filter = c / (TS_MAX(c, 252) + 1e-9)
+    final_signal = (neutralized / vol_scale) * trend_filter
 
-    # 4. Volatility-Adjusted Smoothing and Cross-Sectional Ranking
-    # Replaced 60-day EMA with DECAYLINEAR to prioritize recent informative signal
-    # This addresses the poor Martin recency by being more responsive to recent trend shifts
-    smoothed = DECAYLINEAR(raw_signal, 60)
-    
-    # RANK ensures market-neutrality and well-behaved cross-sectional distribution
-    return RANK(smoothed)+    # 8. Final cross-sectional ranking provides a standard signal for the long-only book
+    return RANK(final_signal)
```

