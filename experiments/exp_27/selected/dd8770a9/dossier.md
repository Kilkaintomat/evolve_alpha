# Фактор `dd8770a9` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid') # Normalized volume measure
    ret = close.pct_change()
    
    # 1. Microstructure: Intraday VWAP pressure (liquidity signal)
    vwap_pressure = (close / vwap) - 1
    
    # 2. Volume-weighted price trend using turnover ratio to normalize stock scale
    vol_ma = turnover.rolling(20).mean()
    price_trend = ret * vol_ma
    
    # 3. Short-term microstructure reversal component (5-day)
    # Introduces mean-reversion to counter sluggish long-term trends
    reversal = -DELTA(ret, 5)
    
    # 4. Volatility scaling: normalize to prevent high-vol junk dominating the rank
    # 60-day window captures stable regime-adjusted volatility
    vol_norm = TS_STD(close, 60) + 1e-9
    raw_signal = (vwap_pressure + price_trend + reversal * 0.5) / vol_norm
    
    # 5. Temporal smoothing: DECAYLINEAR (90 bars) significantly reduces turnover
    # to align with target rank autocorrelation and persistence constraints
    smoothed = DECAYLINEAR(raw_signal, 90)
    
    # 6. Cross-sectional stabilization: ZSCORE ensures a standard normal distribution
    # required for the beta-neutral projection mechanism
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.4227 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.3278 | она же до штрафа за оборот |
| `rank_ic` | +0.0148 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3769 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1540 | RankICIR на окне допуска |
| `sharpe_val` | +0.3946 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5987 | Calmar там же |
| `mdd_val` | +0.3580 | максимальная просадка там же |
| `b2_sharpe` | -0.3034 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0511 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0383 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +37.9323 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9455 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9708 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5238e2ef`; explore=`5435b286`; inspirations=`413b2e9d`, `70727224`

## Why this mutation
The refined microstructure mechanism incorporates volume-weighting (turnover ratio) and a short-term mean-reversion component to balance the stability of the long-term trend, addressing the high factor turnover while improving signal responsiveness.

## Insights used
- The signal combines vwap_pressure and price_trend, but the turnover (43.4) is too high. Replace DECAYLINEAR with a slower EMA or expand the window to reduce churn.
- Rank autocorrelation (0.902) is high; the factor is sluggish. Introduce a short-term reversal component using a 5-day return delta to capture latent microstructure alpha.
- Price trend uses raw volume which is noisy. Use turnover (volume/shares outstanding) instead of raw volume to normalize for differences in stock scale.

## Concrete changes from the parent
1. **Replaced raw volume with a turnover-ratio normalized volume weight and integrated a 5-day return reversal term.** — Normalizing by turnover accounts for scale differences across stocks, preventing large caps from skewing the signal, while the reversal term introduces a faster alpha component to counteract the sluggishness of the long-term trend.
2. **Expanded the DECAYLINEAR smoothing window and incorporated volatility scaling using a 60-day window.** — Increasing the smoothing window reduces autocorrelation and churn, while stable 60-day volatility scaling prevents high-volatility regimes from destabilizing the cross-sectional ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dd8770a9` | 11 | evolved | -2.4227 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5238e2ef.py
+++ child/dd8770a9.py
@@ -1,29 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
+import numpy as np
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, DELTA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing components for microstructure and macro analysis
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    brent = panel['brent'].unstack('secid') # Exogenous macro context (oil)
-
-    # Use the high/low ratio as a proxy for the Corwin-Schultz spread
-    # This captures microstructure noise and liquidity stress
-    micro_signal = (h / l) - 1
-
-    # Incorporate Brent oil trend as a regime-based multiplier
-    # Higher volatility in oil often precedes systematic regime shifts
-    brent_trend = brent / TS_MEAN(brent, 20) - 1
-    regime_adjusted = micro_signal * brent_trend
-
-    # Smooth the signal using DECAYLINEAR to extend the information horizon
-    # and reduce susceptibility to daily microstructure noise (turnover reduction)
-    smoothed = DECAYLINEAR(regime_adjusted, 20)
-
-    # Rank cross-sectionally to ensure beta-neutral robustness
-    # and provide a clean signal for the projection harness
-    ranked = RANK(smoothed)
-
-    # Return ZSCORE to normalize the distribution for the long-short book
-    return ZSCORE(ranked)+    # Unstack primitives for per-security processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid') # Normalized volume measure
+    ret = close.pct_change()
+    
+    # 1. Microstructure: Intraday VWAP pressure (liquidity signal)
+    vwap_pressure = (close / vwap) - 1
+    
+    # 2. Volume-weighted price trend using turnover ratio to normalize stock scale
+    vol_ma = turnover.rolling(20).mean()
+    price_trend = ret * vol_ma
+    
+    # 3. Short-term microstructure reversal component (5-day)
+    # Introduces mean-reversion to counter sluggish long-term trends
+    reversal = -DELTA(ret, 5)
+    
+    # 4. Volatility scaling: normalize to prevent high-vol junk dominating the rank
+    # 60-day window captures stable regime-adjusted volatility
+    vol_norm = TS_STD(close, 60) + 1e-9
+    raw_signal = (vwap_pressure + price_trend + reversal * 0.5) / vol_norm
+    
+    # 5. Temporal smoothing: DECAYLINEAR (90 bars) significantly reduces turnover
+    # to align with target rank autocorrelation and persistence constraints
+    smoothed = DECAYLINEAR(raw_signal, 90)
+    
+    # 6. Cross-sectional stabilization: ZSCORE ensures a standard normal distribution
+    # required for the beta-neutral projection mechanism
+    return ZSCORE(smoothed)
```

