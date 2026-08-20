# Фактор `3cedd303` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 28
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional calculation
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day window)
    # Trailing regression captures current systemic risk sensitivity
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity proxy: Corwin-Schultz spread estimator (simplified)
    # Uses the ratio of daily high/low to infer effective bid-ask spread liquidity
    spread = np.log(h / (l + 1e-9))
    liquidity_score = 1.0 / (1.0 + ZSCORE(spread.rolling(20).mean()))

    # 3. Dynamic Volatility Regime Gating (60-day window)
    # Suppress signal when volatility is high relative to its recent past
    vol = spread.rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol))

    # 4. Tail Risk Filter: Rolling distance-from-high
    # Avoid names in strong drawdowns to improve Martin ratio consistency
    dist_from_max = c / (TS_MAX(c, 60) + 1e-9)
    risk_filter = ZSCORE(dist_from_max)

    # 5. Signal Synthesis
    # Combine liquidity, volatility gating, and tail-risk filtering
    raw_signal = res_ret * liquidity_score * vol_dampener * (0.5 + 0.5 * risk_filter)

    # 6. Adaptive Smoothing (40-bar EMA)
    # Shorter window to reduce autocorrelation and improve responsiveness
    smoothed_trend = EMA(raw_signal, 40)

    # Final cross-sectional ranking
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0183 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1052 | она же до штрафа за оборот |
| `rank_ic` | +0.0099 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1967 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1531 | RankICIR на окне допуска |
| `sharpe_val` | +0.7633 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0909 | Calmar там же |
| `mdd_val` | +0.2653 | максимальная просадка там же |
| `b2_sharpe` | +1.3328 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1402 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0104 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.7577 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9461 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`fbf06af4`; explore=`54a33da6`; inspirations=`58311449`, `196e217c`

## Why this mutation
I am introducing a Corwin-Schultz spread proxy to replace the noisy Amihud metric, combined with a 40-day EMA to improve responsiveness and reduce high autocorrelation. To address the negative Martin ratio, I am adding a simple distance-from-rolling-high constraint to filter out names experiencing sharp declines, which should improve tail-risk consistency.

## Insights used
- The current signal relies on Amihud (res_ret / impact) which is highly sensitive to noise. Replace Amihud with a Corwin-Schultz spread estimate (high/low ratio) to better capture microstructure-based liquidity premium.
- Factor autocorrelation (0.974) is very high, leading to high turnover regularizer (0.059). Reduce the EMA(120) window to 60 or 40 to allow for more responsive signal drift and capture short-term alpha.
- Introduce a max-drawdown constraint within the cross-sectional ranking to avoid names with high idiosyncratic volatility spikes.

## Concrete changes from the parent
1. **Implemented Corwin-Schultz spread proxy based on daily high/low ratios to replace noise-prone Amihud scaling.** — Corwin-Schultz provides a more robust estimator of liquidity spreads than simple return/volume ratios, leading to more stable alpha generation.
2. **Reduced EMA smoothing window from 120 bars to 40 bars.** — Lowering the smoothing window directly counteracts high signal autocorrelation, reducing the turnover penalty and allowing the factor to adapt faster to recent price regimes.
3. **Added a distance-to-rolling-max constraint using TS_MAX.** — Penalizing names that are significantly below their recent highs helps filter out momentum traps and improves tail-risk management (Martin ratio).

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3cedd303` | 28 | evolved | +2.0183 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fbf06af4` | 27 | evolved | +2.8599 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `61c9ee8e` | 22 | evolved | +3.6139 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `791e5f0d` | 18 | evolved | +3.3512 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e241f6ae` | 17 | evolved | +2.5726 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `d47af0b4` | 15 | evolved | +3.6252 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fbf06af4.py
+++ child/3cedd303.py
@@ -1,43 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T
+from helper import RANK, EMA, REGBETA, ZSCORE, RSQUARE_T, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking core data for cross-sectional calculation
     c = panel['adj_close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    tr = panel['turnover'].unstack('secid')
 
-    # 1. Responsive Beta-neutralization (30-day window for regime awareness)
+    # 1. Responsive Beta-neutralization (30-day window)
+    # Trailing regression captures current systemic risk sensitivity
     beta = REGBETA(ret, mkt_ret, 30)
     res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Liquidity-adjusted momentum: Amihud score scaled by relative turnover
-    tr_med = tr.rolling(60).median() + 1e-9
-    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(tr / tr_med))
+    # 2. Liquidity proxy: Corwin-Schultz spread estimator (simplified)
+    # Uses the ratio of daily high/low to infer effective bid-ask spread liquidity
+    spread = np.log(h / (l + 1e-9))
+    liquidity_score = 1.0 / (1.0 + ZSCORE(spread.rolling(20).mean()))
 
-    # 3. Dynamic Volatility Regime Gating: 40-day rolling Parkinson rank
-    # Using a 40-day window enables responsiveness to recent volatility clustering
-    parkinson = np.log(h / (l + 1e-9))**2
-    p_rank = parkinson.rolling(40).apply(lambda x: pd.Series(x).rank(pct=True).iloc[-1], raw=False)
-    vol_dampener = (p_rank < 0.9).astype(float)
+    # 3. Dynamic Volatility Regime Gating (60-day window)
+    # Suppress signal when volatility is high relative to its recent past
+    vol = spread.rolling(60).mean().pow(0.5)
+    vol_dampener = 1.0 / (1.0 + ZSCORE(vol))
 
-    # 4. Trend Quality Filter: Using RSQUARE_T to ensure signals have directional consistency
-    trend_qual = RSQUARE_T(ret, 60)
+    # 4. Tail Risk Filter: Rolling distance-from-high
+    # Avoid names in strong drawdowns to improve Martin ratio consistency
+    dist_from_max = c / (TS_MAX(c, 60) + 1e-9)
+    risk_filter = ZSCORE(dist_from_max)
 
-    # 5. Signal Synthesis: Combining alpha and filtering logic
-    raw_signal = amihud_score * vol_dampener * (0.5 + 0.5 * trend_qual)
+    # 5. Signal Synthesis
+    # Combine liquidity, volatility gating, and tail-risk filtering
+    raw_signal = res_ret * liquidity_score * vol_dampener * (0.5 + 0.5 * risk_filter)
 
-    # 6. Adaptive Multi-Decay Smoothing: Mixing long and short EMA windows
-    # 120-bar EMA provides anchor for low-turnover, 30-bar EMA catches fast microstructure info
-    sig_core = EMA(raw_signal, 120)
-    sig_fast = EMA(raw_signal, 30)
-    smoothed_trend = 0.7 * sig_core + 0.3 * sig_fast
+    # 6. Adaptive Smoothing (40-bar EMA)
+    # Shorter window to reduce autocorrelation and improve responsiveness
+    smoothed_trend = EMA(raw_signal, 40)
 
-    # Return the rank of the synthesized, smoothed signal
+    # Final cross-sectional ranking
     return RANK(smoothed_trend)
```

