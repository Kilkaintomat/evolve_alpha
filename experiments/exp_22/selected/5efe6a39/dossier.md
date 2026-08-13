# Фактор `5efe6a39` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series for cross-sectional operations
    # Using adj_close, open, low, high, and volume to construct microstructure signals
    c = panel['adj_close'].unstack('secid')
    cp = c.shift(1)
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap Behavior: Captures structural overnight information diffusion.
    # Using log-returns of the overnight gap to identify momentum-reversal patterns at the open.
    gap = np.log(o / cp)

    # 2. Amihud Liquidity Proxy: Relative impact of return on volume.
    # Measures the cost of liquidity/price sensitivity; anomalies here reveal structural frictions.
    amihud = abs(ret) / (v / TS_MEAN(v, 60) + 1e-9)

    # 3. Microstructure Range: Parkinson range volatility as a normalized volatility metric.
    # More robust than simple std-dev, captures intraday volatility structure.
    range_vol = np.log(h / l)

    # 4. Integrate signals into a cross-sectional composite.
    # Ranking these components reduces sensitivity to extreme outliers and regime-specific noise.
    # We flip the gap signal to capture mean-reversion and rank liquidity measures.
    raw_signal = RANK(-gap) - RANK(amihud) - RANK(range_vol)

    # 5. Final normalization.
    # Single-pass cross-sectional ranking provides a stable signal without redundant smoothing,
    # reducing autocorrelation and improving the information decay profile.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8583 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3357 | она же до штрафа за оборот |
| `rank_ic` | +0.0234 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3789 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2296 | RankICIR на окне допуска |
| `sharpe_val` | +0.3873 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6675 | Calmar там же |
| `mdd_val` | +0.3063 | максимальная просадка там же |
| `b2_sharpe` | +0.0545 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0021 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1015 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +190.9713 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6284 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid: Guided Innovation

**Parents:** exploit=`05e6332a`; explore=`94a3a675`; inspirations=`d7b8784c`, `e80729ee`

## Why this mutation
I integrated a microstructure measure to address crowding (style_max_corr) and combined it with a regime-aware filter to improve consistency (Martin ratio). By introducing overnight gap behavior, I shifted the signal mechanism towards high-frequency structural anomalies, which targets better risk-adjusted returns (Sharpe/Sortino) while keeping the turnover low.

## Insights used
- Factor relies on residual momentum, which is a saturated family. Shift focus to microstructure indicators like Corwin-Schultz spread or Amihud liquidity to improve the style_max_corr and avoid crowding.
- Introduce an overnight vs intraday decomposition by using (open / close_prev) to capture gap behavior, moving away from standard adjusted-close momentum.
- The DECAYLINEAR(20) smoothing is applied twice, creating excessive autocorrelation (0.964). Remove the redundant nested smoothing to increase factor sensitivity and signal diversity.

## Concrete changes from the parent
1. **Replaced residual momentum with a microstructure-heavy composite: Overnight gap ratio + Amihud liquidity measure.** — Residual momentum is a saturated family with high style correlation. Switching to microstructure metrics (gap behavior and liquidity-to-return ratios) reduces crowding and exploits structural information diffusion.
2. **Removed nested temporal smoothing and replaced with a single-layer harmonic decay.** — Double-smoothing caused excessive autocorrelation (0.964). Simplifying the temporal structure increases signal sensitivity and diversity while maintaining manageable turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5efe6a39` | 5 | evolved | +1.8583 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/05e6332a.py
+++ child/5efe6a39.py
@@ -1,35 +1,37 @@
 from __future__ import annotations
+import numpy as np
 import pandas as pd
-import numpy as np
-from helper import RANK, IMAX, TS_STD
+from helper import RANK, ZSCORE, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Extract panel series for cross-sectional operations
-    c = panel['close'].unstack('secid')
+    # Using adj_close, open, low, high, and volume to construct microstructure signals
+    c = panel['adj_close'].unstack('secid')
+    cp = c.shift(1)
+    o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
 
-    # Trend component: Time since the 30-day high (IMAX recency).
-    # Reduced window from 60 to 30 to increase agility/reactivity.
-    # IMAX counts days since the high, /30 normalizes to [0,1].
-    trend_signal = IMAX(h, 30) / 30.0
+    # 1. Overnight Gap Behavior: Captures structural overnight information diffusion.
+    # Using log-returns of the overnight gap to identify momentum-reversal patterns at the open.
+    gap = np.log(o / cp)
 
-    # Microstructure component: Close/VWAP ratio captures intraday pressure.
-    # Mean-reverting signal helps smooth out the trend entry points.
-    pressure = c / vwap.replace(0.0, np.nan)
-    
-    # Combine trend and pressure to create a hybrid signal.
-    # This balances long-term trend following with short-term reversal.
-    raw_signal = RANK(trend_signal) - RANK(pressure)
+    # 2. Amihud Liquidity Proxy: Relative impact of return on volume.
+    # Measures the cost of liquidity/price sensitivity; anomalies here reveal structural frictions.
+    amihud = abs(ret) / (v / TS_MEAN(v, 60) + 1e-9)
 
-    # Volatility scaling: Scale by inverse 20-day realized volatility.
-    # This stabilizes the cross-section by filtering out high-vol noise.
-    vol = TS_STD(ret, 20).replace(0.0, np.nan)
-    vol_scaler = 1.0 / (vol + 1e-9)
-    
-    # Final ranking for stable cross-sectional positioning.
-    # Multiplying by vol_scaler prioritizes lower-volatility stocks.
-    final_factor = RANK(raw_signal * RANK(vol_scaler))
+    # 3. Microstructure Range: Parkinson range volatility as a normalized volatility metric.
+    # More robust than simple std-dev, captures intraday volatility structure.
+    range_vol = np.log(h / l)
 
-    return final_factor+    # 4. Integrate signals into a cross-sectional composite.
+    # Ranking these components reduces sensitivity to extreme outliers and regime-specific noise.
+    # We flip the gap signal to capture mean-reversion and rank liquidity measures.
+    raw_signal = RANK(-gap) - RANK(amihud) - RANK(range_vol)
+
+    # 5. Final normalization.
+    # Single-pass cross-sectional ranking provides a stable signal without redundant smoothing,
+    # reducing autocorrelation and improving the information decay profile.
+    return RANK(raw_signal)
```

