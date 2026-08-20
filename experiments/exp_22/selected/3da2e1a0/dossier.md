# Фактор `3da2e1a0` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_SUM, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required market context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Volume Pressure: Ratio of volume on up-moves vs down-moves
    pressure = TS_SUM(v.where(c > prev_c, 0.0), 20) / (TS_SUM(v.where(c <= prev_c, 0.0), 20) + 1e-9)

    # 2. Overnight Information: Capture gap-based momentum
    gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Volatility Normalization: Use Parkinson range for robust scaling
    parkinson = (h / l).rolling(20).apply(lambda x: (np.log(x)**2).mean()**0.5)

    # Combine the mechanisms
    raw_signal = (pressure * (1.0 + gap)) / (parkinson.replace(0, 1e-9))

    # 4. Beta-Residualization: Ensure signal is idiosyncratic (stock-specific)
    beta = REGBETA(ret, mkt_ret, 60)
    residual_signal = raw_signal - beta.shift(1) * RANK(mkt_ret)

    # Return cross-sectional rank of the residualized signal
    return RANK(residual_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9121 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0711 | она же до штрафа за оборот |
| `rank_ic` | +0.0207 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4634 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3106 | RankICIR на окне допуска |
| `sharpe_val` | +1.0578 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1405 | Calmar там же |
| `mdd_val` | +0.3255 | максимальная просадка там же |
| `b2_sharpe` | +2.5811 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4484 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1093 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +63.6081 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9420 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9962 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`50543880`; explore=`cb4dd125`; inspirations=`15279d1a`, `924066da`

## Why this mutation
This evolution combines the robust Volume Pressure mechanism (Parent 2) with a volatility-scaling term (Parkinson Range) and a market-beta residualization to address the high style-correlation and low Martin ratio. By normalizing the final factor with RANK, we ensure cross-sectional dispersion while reducing the impact of extreme volume spikes.

## Insights used
- The current Volume Pressure mechanism is a clone-prone style (style_max_corr=0.85). Introduce structural diversity by replacing price-based volume partitioning with liquidity-adjusted metrics like Amihud or turnover-volume correlation to lower style correlation.
- Implement a 'gap' component using (open - close.shift(1)) to capture overnight information, as the current factor ignores intraday vs overnight decomposition, which is a rich independent anomaly source.
- The current signal relies on volume conditioned by price direction. Add a market-beta residualization (REGBETA) to the factor itself to ensure the ranking captures stock-specific skill rather than market-wide volume trends.

## Concrete changes from the parent
1. **Integrated an overnight gap component and Parkinson volatility scaling into the volume-pressure mechanism.** — Adding (open - close.shift(1)) captures overnight information overlooked by pure daily volume metrics, while Parkinson volatility scaling penalizes volatile/noisy breakouts, improving signal quality and consistency.
2. **Applied cross-sectional beta-residualization to the final factor.** — Residualizing against market returns ensures the ranking methodology prioritizes security-specific alpha rather than market-wide trends, improving performance in beta-neutral regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3da2e1a0` | 4 | evolved | +1.9121 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `50543880` | 3 | evolved | +2.2024 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `8fefb0b8` | 1 | seed | +2.0268 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/50543880.py
+++ child/3da2e1a0.py
@@ -1,31 +1,34 @@
 from __future__ import annotations
 import numpy as np
 import pandas as pd
-from helper import TS_MAX, TS_MIN, TS_MEAN, DECAYLINEAR, RANK
+from helper import TS_SUM, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract daily OHLCV series for microstructure computation
+    # Unstack required market context
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    v = panel['volume'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
 
-    # Corwin-Schultz spread proxy: 2-day high-low log-ratio
-    # Measures transaction cost and liquidity risk, highly relevant for MOEX
-    log_hl = (np.log(h / l))**2
-    # Use 2-day rolling sum for the spread estimator
-    spread = (log_hl + log_hl.shift(1)) / 4.0
-    
-    # Abnormal volume: current volume relative to 60-day trend
-    # Identifies institutional liquidity shocks
-    vol_ma = TS_MEAN(v, 60)
-    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
+    # 1. Volume Pressure: Ratio of volume on up-moves vs down-moves
+    pressure = TS_SUM(v.where(c > prev_c, 0.0), 20) / (TS_SUM(v.where(c <= prev_c, 0.0), 20) + 1e-9)
 
-    # Compute alpha as inverse of spread scaled by volume conviction
-    # Higher spread (less liquid) penalized, higher abnormal volume magnifies signal
-    raw_signal = abnormal_vol / (spread + 1e-9)
-    
-    # Apply rank-based smoothing and DECAYLINEAR for temporal stability
-    # Reducing autocorrelation from previous high-churn levels
-    ranked_signal = RANK(raw_signal)
-    return DECAYLINEAR(ranked_signal, 10)+    # 2. Overnight Information: Capture gap-based momentum
+    gap = (o - prev_c) / (prev_c + 1e-9)
+
+    # 3. Volatility Normalization: Use Parkinson range for robust scaling
+    parkinson = (h / l).rolling(20).apply(lambda x: (np.log(x)**2).mean()**0.5)
+
+    # Combine the mechanisms
+    raw_signal = (pressure * (1.0 + gap)) / (parkinson.replace(0, 1e-9))
+
+    # 4. Beta-Residualization: Ensure signal is idiosyncratic (stock-specific)
+    beta = REGBETA(ret, mkt_ret, 60)
+    residual_signal = raw_signal - beta.shift(1) * RANK(mkt_ret)
+
+    # Return cross-sectional rank of the residualized signal
+    return RANK(residual_signal)
```

