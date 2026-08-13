# Фактор `b1ac8588` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, SHIFT, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and open data for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure component: VWAP divergence (volume-heavy price pressure)
    micro = (vwap - c) / (c + 1e-6)
    
    # 2. Directional component: turnover-weighted directional count (40-day trend intensity)
    up = (c > prev_c).astype(float) * vol
    dn = (c < prev_c).astype(float) * vol
    trend = TS_MEAN(up, 40) - TS_MEAN(dn, 40)

    # 3. New Mechanism: Overnight gap behavior (Gap vs Intra-day move)
    # Captures mean-reversion or momentum following overnight information
    gap = (o / prev_c) - 1.0
    intra = (c / o) - 1.0
    gap_signal = gap * -1.0 # Simple mean reversion on gaps
    
    # 4. Volatility dampening: Parkinson Range Volatility (High-Low range)
    # Provides a more robust regime-switch scalar than return std
    parkinson = (np.log(h / (l + 1e-9)) ** 2).rolling(20, min_periods=10).mean()
    vol_scale = parkinson + 1e-6
    
    # Combined signal construction:
    # Using a composite of trend, micro-divergence, and overnight gap behavior
    # Weighted for moderate responsiveness and style diversification
    raw_signal = (trend * 0.5 + micro * 0.3 + gap_signal * 0.2)
    
    # Final signal normalization by Parkinson range to stabilize drawdown consistency
    return raw_signal / vol_scale
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9595 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.0733 | она же до штрафа за оборот |
| `rank_ic` | +0.0116 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.6974 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1314 | RankICIR на окне допуска |
| `sharpe_val` | +0.0651 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3685 | Calmar там же |
| `mdd_val` | +0.3627 | максимальная просадка там же |
| `b2_sharpe` | +0.1893 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0195 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0165 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.5222 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9258 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`511177cb`; explore=`0df0c3c7`; inspirations=`7d7e9a87`, `82b0e68f`

## Why this mutation
This mutation preserves the structural strength of the volume-weighted VWAP divergence mechanism while addressing the identified weaknesses in Martin ratio and style correlation. By incorporating a Parkinson range volatility scalar and an overnight gap feature, we introduce independent information sources that improve risk-adjusted returns and diversify the factor's signal alpha.

## Insights used
- Martin_recency (-3.002) is negative, suggesting poor consistent performance across time. Introduce a volatility-scaling term (e.g., divide by TS_STD) to penalize high-drawdown episodes.
- Incorporating the ratio of (Open/Close_prev) vs (Close/Open) could provide a new, independent information source not currently captured by the 40-bar trend trend_component.
- Exploring Parkinson range volatility (high-low) may provide more stable scaling and better risk-adjusted returns

## Concrete changes from the parent
1. **Implemented a Parkinson range volatility scalar to replace standard deviation volatility scaling.** — Parkinson volatility (using High and Low prices) provides a more robust estimate of intraday price range variations compared to standard deviations of daily returns, which helps stabilize the factor during market stress and improves consistency (Martin ratio).
2. **Integrated an overnight gap return component as an independent alpha source.** — Overnight price action often captures information distinct from intraday trends; including the ratio of overnight returns vs. intraday returns decorrelates the factor from pure momentum, lowering style correlation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b1ac8588` | 3 | evolved | +0.9595 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `511177cb` | 2 | evolved | +1.8249 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9e3f0d53` | 1 | seed | +1.1380 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/511177cb.py
+++ child/b1ac8588.py
@@ -1,26 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_MAX, TS_MIN
+import numpy as np
+from helper import TS_MEAN, TS_STD, SHIFT, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price data for range calculation
-    h = panel["high"].unstack("secid")
-    lo = panel["low"].unstack("secid")
-    c = panel["close"].unstack("secid")
-    v = panel["volume"].unstack("secid")
+    # Extract necessary price, volume, and open data for signal construction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     
-    # Normalize price within the rolling 30-day high-low range to capture mean-reversion potential
-    # Adding small epsilon to avoid division by zero during flat market periods
-    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
-    raw_oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)
+    # 1. Microstructure component: VWAP divergence (volume-heavy price pressure)
+    micro = (vwap - c) / (c + 1e-6)
     
-    # Incorporate relative volume to weight the oscillator by liquidity,
-    # capturing price-volume divergence (anomalous volume at price extremes)
-    # Using a 20-day mean of volume for the normalization base
-    volume_ratio = v / v.rolling(20, min_periods=10).mean()
-    weighted_signal = raw_oscillator * volume_ratio
+    # 2. Directional component: turnover-weighted directional count (40-day trend intensity)
+    up = (c > prev_c).astype(float) * vol
+    dn = (c < prev_c).astype(float) * vol
+    trend = TS_MEAN(up, 40) - TS_MEAN(dn, 40)
+
+    # 3. New Mechanism: Overnight gap behavior (Gap vs Intra-day move)
+    # Captures mean-reversion or momentum following overnight information
+    gap = (o / prev_c) - 1.0
+    intra = (c / o) - 1.0
+    gap_signal = gap * -1.0 # Simple mean reversion on gaps
     
-    # Apply EMA smoothing to reduce signal churn and transaction costs,
-    # targeting the high turnover issues seen in raw signal variants.
-    # Decay factor set to 0.1 for balanced information horizon.
-    return EMA(weighted_signal, 20)+    # 4. Volatility dampening: Parkinson Range Volatility (High-Low range)
+    # Provides a more robust regime-switch scalar than return std
+    parkinson = (np.log(h / (l + 1e-9)) ** 2).rolling(20, min_periods=10).mean()
+    vol_scale = parkinson + 1e-6
+    
+    # Combined signal construction:
+    # Using a composite of trend, micro-divergence, and overnight gap behavior
+    # Weighted for moderate responsiveness and style diversification
+    raw_signal = (trend * 0.5 + micro * 0.3 + gap_signal * 0.2)
+    
+    # Final signal normalization by Parkinson range to stabilize drawdown consistency
+    return raw_signal / vol_scale
```

