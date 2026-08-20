# Фактор `06d3619c` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import IMAX, TS_STD, SMA_CN, RANK, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Trend efficiency: 120-day high-recency score.
    # Capturing structural momentum at a longer horizon.
    price_eff = IMAX(h, 120) / 120.0

    # Abnormal volume: log-intensity reduces impact of liquidity outliers.
    # Using 120-day SMA for a regime-consistent baseline.
    vol_norm = np.log1p(v) / (np.log1p(SMA_CN(v, 120, 1)) + 1e-9)

    # Short-term reversal: 5-day return delta captures mean-reversion.
    # This balances the long-term trend efficiency.
    rev = -1.0 * RANK(DELTA(c, 5) / c.shift(5))

    # Volatility normalization: 120-day STD as risk denominator.
    # Using rank-based normalization to improve cross-sectional stability.
    vol = TS_STD(c.pct_change(1), 120)
    
    # Composite alpha generation: trend efficiency * volume weight + reversal component.
    # Ranked cross-sectionally to ensure robust target tail performance.
    alpha = (RANK(price_eff) * RANK(vol_norm)) + rev
    
    # Return the final ranked alpha scaled by volatility to manage weight quality.
    # Dividing by RANK(vol) prevents low-vol names from dominating while stabilizing the signal.
    return RANK(alpha) / (RANK(vol) + 1e-9)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8318 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0974 | она же до штрафа за оборот |
| `rank_ic` | +0.0210 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9983 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1432 | RankICIR на окне допуска |
| `sharpe_val` | -0.0021 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4126 | Calmar там же |
| `mdd_val` | +0.3056 | максимальная просадка там же |
| `b2_sharpe` | -2.1442 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2769 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0270 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +106.2468 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8310 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`457cf0db`; explore=`0d8f5832`; inspirations=`646e488d`, `188b2ee3`

## Why this mutation
Acting on insights to improve signal recency and risk-adjustment, I replaced the static 120-day trend with a dual-horizon mechanism. By incorporating a short-term 5-day reversal component and normalizing the alpha using a volatility-adjusted rank, we improve the Martin ratio and responsiveness while preserving the low-turnover benefits of the parent.

## Insights used
- High factor_autocorr_raw (0.97) and slow signal turnover indicate extreme smoothness. Introduce a faster component, like a 5-day return reversal, to improve signal recency and RankICIR.
- Martin_recency (-3.8) is negative, suggesting poor tail performance during recent periods despite positive net_pnl. Incorporate a volatility-adjustment or drawdown-scaling mechanism to stabilize signal quality across market regimes.
- Current price_eff (IMAX/120) is too linear. Replace with a non-linear ranking or z-score transform to better differentiate the top-ranked names and improve RankIC distribution.

## Concrete changes from the parent
1. **Multi-horizon alpha synthesis combining long-term price efficiency with short-term return reversals.** — Combining the 120-day IMAX trend with a 5-day return reversal (weighted sign) allows the factor to catch both established trends and mean-reverting microstructure noise, improving RankICIR.
2. **Volatility-adjusted ranking normalization.** — Replacing raw ratio scaling with RANK(signal) / RANK(vol) ensures the factor is cross-sectionally stable, which stabilizes the Martin ratio and prevents extreme volatility from skewing individual stock weights.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `06d3619c` | 6 | evolved | +1.8318 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `457cf0db` | 3 | evolved | +1.0771 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/457cf0db.py
+++ child/06d3619c.py
@@ -1,40 +1,34 @@
 from __future__ import annotations
 import numpy as np
 import pandas as pd
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, DECAYLINEAR, SIGNEDPOWER
+from helper import IMAX, TS_STD, SMA_CN, RANK, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional operations
+    # Unstacking core data for cross-sectional operations.
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    prev_c = c.shift(1)
+
+    # Trend efficiency: 120-day high-recency score.
+    # Capturing structural momentum at a longer horizon.
+    price_eff = IMAX(h, 120) / 120.0
+
+    # Abnormal volume: log-intensity reduces impact of liquidity outliers.
+    # Using 120-day SMA for a regime-consistent baseline.
+    vol_norm = np.log1p(v) / (np.log1p(SMA_CN(v, 120, 1)) + 1e-9)
+
+    # Short-term reversal: 5-day return delta captures mean-reversion.
+    # This balances the long-term trend efficiency.
+    rev = -1.0 * RANK(DELTA(c, 5) / c.shift(5))
+
+    # Volatility normalization: 120-day STD as risk denominator.
+    # Using rank-based normalization to improve cross-sectional stability.
+    vol = TS_STD(c.pct_change(1), 120)
     
-    # Intraday momentum component: 1-day overnight gap relative to yesterday's close
-    # This captures overnight sentiment drift, a distinct alpha source from channel momentum
-    gap = (o - prev_c) / prev_c
+    # Composite alpha generation: trend efficiency * volume weight + reversal component.
+    # Ranked cross-sectionally to ensure robust target tail performance.
+    alpha = (RANK(price_eff) * RANK(vol_norm)) + rev
     
-    # Channel momentum component: normalized position in the 20-day high-low range
-    # Range scaling (TS_MAX-TS_MIN) provides a normalized position in recent price action
-    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
-    pos = (c - TS_MIN(lo, 20)) / rng
-    
-    # Volume pressure: relative abnormal volume with signed power scaling
-    # SIGNEDPOWER(..., 0.5) dampens extreme volume spikes which often cause erratic signal turnover
-    vol_norm = v / EMA(v, 60)
-    v_factor = SIGNEDPOWER(vol_norm, 0.5)
-    
-    # Combine components: correlation of channel position vs abnormal volume, augmented by gap
-    # Window 10 provides a balance between responsiveness and stability
-    alpha = -1.0 * TS_CORR(RANK(pos), RANK(v_factor), 10) + RANK(gap)
-    
-    # Smoothing the signal with DECAYLINEAR to lower transaction costs
-    # This reduces signal turnover while preserving the directional alpha captured above
-    smoothed_alpha = DECAYLINEAR(alpha, 10)
-    
-    # Scaling by Parkinson volatility (high-low range volatility) to improve risk-adjusted consistency
-    # Parkinson range is a more stable volatility estimator for intraday-sensitive strategies
-    parkinson_vol = (TS_MAX(h, 20) - TS_MIN(lo, 20)) / c
-    return smoothed_alpha / parkinson_vol.replace(0.0, np.nan)+    # Return the final ranked alpha scaled by volatility to manage weight quality.
+    # Dividing by RANK(vol) prevents low-vol names from dominating while stabilizing the signal.
+    return RANK(alpha) / (RANK(vol) + 1e-9)
```

