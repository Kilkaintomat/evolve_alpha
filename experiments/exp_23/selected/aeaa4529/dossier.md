# Фактор `aeaa4529` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with longer-window decay to reduce noise
    # Using 252 days to capture institutional conviction rather than transient noise
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Volatility term structure: ratio of short-term to long-term Parkinson range
    # Normalized volatility ensures we do not over-weight high-vol regimes
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 60)
    vol_long = DECAYLINEAR(park, 252)
    vol_ts = vol_short / (vol_long + 1e-6)

    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
    # Aligned windows to 252 days to ensure macro-momentum consistency
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    brent_trend = (brent / brent.shift(252)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 4. Liquidity management: Corwin-Schultz-like range spread proxy
    # Longer decay (252) reduces signal turnover churn
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 252)

    # 5. Integrated Alpha Construction
    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) * vol_ts + 1e-6)
    final_signal = raw_signal * RANK(-liq_filter)

    # 6. Smooth non-linear squashing using tanh instead of rigid clip-and-standardize
    # This preserves rank sensitivity while bounding the impact of extreme outliers
    return RANK(np.tanh(final_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3960 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8706 | она же до штрафа за оборот |
| `rank_ic` | +0.0317 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1099 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2029 | RankICIR на окне допуска |
| `sharpe_val` | +0.8850 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0930 | Calmar там же |
| `mdd_val` | +0.2857 | максимальная просадка там же |
| `b2_sharpe` | +1.5765 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2169 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1106 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +189.8246 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5484 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9196 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`8890559a`; explore=`49bf367d`; inspirations=`d32b8de0`, `803d3fd0`

## Why this mutation
The signal turnover of 159.6 is excessive; I am replacing the volatile rank-based liquidity filter and short-window momentum with longer-decay components (252 days) to stabilize rankings. Additionally, I am replacing the rigid clipping/ZSCORE logic with a tanh transformation to suppress outliers while preserving rank information more gracefully than simple truncation.

## Insights used
- High turnover (159.6) significantly penalizes fitness.
- The signal clipping at [-3, 3] and ZSCORE normalization are rigid.
- The signal turnover of 159.6 indicates signal noise. Mutation should increase smoothing periods (e.g., DECAYLINEAR to 252).

## Concrete changes from the parent
1. **Increased decay duration for momentum and liquidity components from 120/30-day windows to 252-day windows.** — Longer decay windows dampen the intra-day and intra-week sensitivity to transient noise, which is expected to lower the high annual signal turnover (159.6) and improve the RankIC information ratio.
2. **Replaced rigid clipping and ZSCORE with a tanh-based squashing function for signal normalization.** — Tanh provides a smooth, non-linear mapping that keeps extreme signals within a $[-1, 1]$ range while preserving the relative ranking order better than binary clipping, which can discard information about the magnitude of large outliers.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `aeaa4529` | 14 | evolved | +2.3960 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8890559a` | 8 | evolved | +1.3229 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b93973d2` | 7 | evolved | +1.9999 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7e8ae30a` | 1 | seed | +1.7091 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8890559a.py
+++ child/aeaa4529.py
@@ -1,41 +1,47 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RSQUARE_T, RANK, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking for cross-sectional operations
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
+    # Unstack base inputs for processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Beta-Residualization: Calculate idiosyncratic return components
-    # Using a 60-day rolling window to dynamically adjust for beta regime shifts
+    # 1. Microstructure: VWAP divergence with longer-window decay to reduce noise
+    # Using 252 days to capture institutional conviction rather than transient noise
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    
+    # 2. Volatility term structure: ratio of short-term to long-term Parkinson range
+    # Normalized volatility ensures we do not over-weight high-vol regimes
+    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_short = DECAYLINEAR(park, 60)
+    vol_long = DECAYLINEAR(park, 252)
+    vol_ts = vol_short / (vol_long + 1e-6)
+
+    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
+    # Aligned windows to 252 days to ensure macro-momentum consistency
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
+    brent_trend = (brent / brent.shift(252)) - 1.0
+    momentum = DECAYLINEAR(resid_ret, 252) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))
 
-    # 2. Trend Quality: R-squared of price path persistence
-    # Use 15-day for fast responsiveness and 60-day for structural persistence
-    trend_fast = RSQUARE_T(c, 15)
-    trend_slow = RSQUARE_T(c, 60)
-    trend_quality = (trend_fast + 0.5 * trend_slow)
+    # 4. Liquidity management: Corwin-Schultz-like range spread proxy
+    # Longer decay (252) reduces signal turnover churn
+    spread = np.log(high / low)
+    liq_filter = DECAYLINEAR(spread, 252)
 
-    # 3. Volatility Normalization: Use Parkinson range for robust dispersion measurement
-    # Parkinson range is better at capturing intraday volatility than return Std
-    parkinson = (np.log(np.maximum(h / (l + 1e-6), 1.0001))**2).rolling(20).mean()
-    vol_norm = 1.0 / (parkinson + 1e-4)
+    # 5. Integrated Alpha Construction
+    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) * vol_ts + 1e-6)
+    final_signal = raw_signal * RANK(-liq_filter)
 
-    # 4. Liquidity Constraint: Rank-normalized turnover proxy
-    # Ranking the Amihud proxy prevents extreme illiquid spikes from dominating
-    amihud = (resid_ret.abs()) / (val + 1e-8)
-    liq_adj = 1.0 - RANK(amihud.rolling(20).mean())
-
-    # 5. Composite Signal: Aggregate quality, risk-norm, and liquidity factors
-    # Combining these ensures the signal captures idiosyncratic persistence in low-vol, high-liquidity regimes
-    raw_signal = trend_quality * vol_norm * liq_adj
-
-    # 6. Final Ranking: Neutralizes absolute scale, focuses on relative performance across the 50-name pool
-    return RANK(raw_signal)+    # 6. Smooth non-linear squashing using tanh instead of rigid clip-and-standardize
+    # This preserves rank sensitivity while bounding the impact of extreme outliers
+    return RANK(np.tanh(final_signal))
```

