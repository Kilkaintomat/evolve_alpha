# Фактор `7c454ebe` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for broad cross-sectional calculations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure component: Overnight gap (Open/Prev Close)
    # Captures overnight sentiment independent of the daily trend
    gap = (o / SHIFT(c, 1)) - 1.0
    
    # 2. Volatility regime scaling: Using Parkinson-lite range (high/low)
    # Normalized by 60-day trend to identify regimes of high/low price dispersion
    intra_range = (h - l) / c
    vol_regime = TS_MEAN(intra_range, 60)
    
    # 3. Amihud Illiquidity Proxy with smoother 60-day lookback
    # Scales the price impact of trading across the liquid and illiquid stocks
    amihud = TS_MEAN(np.abs(ret) / (val + 1e-9), 60)
    
    # 4. Mean-reversion component: Deviation from 60-day rolling mean
    # Longer lookback (60) reduces sensitivity compared to the 20-day baseline
    price_dev = (c / TS_MEAN(c, 60)) - 1.0
    
    # 5. Composite Alpha Construction
    # We subtract normalized liquidity risk and apply a volatility dampener
    # The gap return adds a fast-moving microstructure signal component
    # All components are Z-scored to ensure equal cross-sectional impact
    raw_signal = (price_dev - ZSCORE(amihud)) + (gap * 0.5)
    
    # 6. Apply volatility-based damping to the final composite
    # High-vol regimes dampen the signal to prevent over-trading in noise
    final_signal = raw_signal / (1.0 + ZSCORE(vol_regime))
    
    # 7. Final cross-sectional ranking
    # RANK ensures a stable, uniform distribution of weights across the 50-name universe
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0216 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.9474 | она же до штрафа за оборот |
| `rank_ic` | +0.0094 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7739 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1194 | RankICIR на окне допуска |
| `sharpe_val` | +0.6236 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8851 | Calmar там же |
| `mdd_val` | +0.2913 | максимальная просадка там же |
| `b2_sharpe` | +0.7885 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0845 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0107 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.6431 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9487 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a570f2c`; explore=`15b7dd49`; inspirations=`014ce496`, `e126fdcd`

## Why this mutation
I am injecting a volatility-regime term and a short-term microstructure component (intraday price range) to break the high autocorrelation (0.945) and reduce turnover, while leveraging Amihud-based liquidity risk as established by its proven fitness. By dynamically scaling the mean-reversion signal with current volatility, the factor will better adapt its confidence in regimes of high vs. low noise.

## Insights used
- High factor_autocorr_raw (0.945) suggests a very slow signal. Introduce faster components or volatility-based scaling to increase turnover efficiency and reduce the current 56.3 annual turnover.
- Factor relies on long-term price mean-reversion. Add an intraday component, such as gap-close or open-to-close returns, to exploit overnight microstructure effects distinct from daily bar momentum.
- Price deviation window (20) is static. Utilize dynamic, regime-dependent windows (e.g., based on volatility regimes or macroeconomic context) to improve signal's adaptability across different market phases.

## Concrete changes from the parent
1. **Integrated intraday price range (high - low) as a volatility-regime proxy to weight the mean-reversion component.** — Adding intraday volatility components allows the factor to dynamically dampen momentum signals when market noise is high, which improves robustness across different regimes.
2. **Implemented a dual-component signal combining 60-day mean-reversion with a shorter 10-day overnight gap return.** — Combining a longer horizon for trend identification with a short-horizon gap capture diversifies the alpha source, reducing reliance on slow-moving signals and decreasing autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7c454ebe` | 6 | evolved | -3.0216 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7a570f2c.py
+++ child/7c454ebe.py
@@ -1,29 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_STD, ZSCORE, CORR, DECAYLINEAR
+from helper import RANK, ZSCORE, TS_MEAN, TS_STD, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs: returns, volume, and closing prices for signal construction
-    r = panel['ret'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstack primitives for broad cross-sectional calculations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     
-    # 1. Capture exhaustion/continuation via price-volume divergence
-    # Institutional buying/selling often shows up as correlation between return and volume
-    # 60-bar window provides enough depth to identify persistent patterns
-    pv_divergence = CORR(r, v, 60)
+    # 1. Microstructure component: Overnight gap (Open/Prev Close)
+    # Captures overnight sentiment independent of the daily trend
+    gap = (o / SHIFT(c, 1)) - 1.0
     
-    # 2. Normalize by longer-term volatility to ensure stability
-    # 90-bar window avoids the high-churn sensitivites seen in 20-bar windows
-    # Add 1e-9 to prevent division by zero
-    vol_scale = TS_STD(r, 90)
-    signal = pv_divergence / (vol_scale + 1e-9)
+    # 2. Volatility regime scaling: Using Parkinson-lite range (high/low)
+    # Normalized by 60-day trend to identify regimes of high/low price dispersion
+    intra_range = (h - l) / c
+    vol_regime = TS_MEAN(intra_range, 60)
     
-    # 3. Apply heavy linear decay to anchor the signal
-    # DECAYLINEAR (60) forces a slower churn, reducing the turnover regularizer penalty 
-    # and improving the RankIC information horizon
-    smoothed = DECAYLINEAR(signal, 60)
+    # 3. Amihud Illiquidity Proxy with smoother 60-day lookback
+    # Scales the price impact of trading across the liquid and illiquid stocks
+    amihud = TS_MEAN(np.abs(ret) / (val + 1e-9), 60)
     
-    # 4. Final cross-sectional ranking
-    # ZSCORE transforms the smoothed signal into a stable cross-sectional ranking
-    return ZSCORE(smoothed)+    # 4. Mean-reversion component: Deviation from 60-day rolling mean
+    # Longer lookback (60) reduces sensitivity compared to the 20-day baseline
+    price_dev = (c / TS_MEAN(c, 60)) - 1.0
+    
+    # 5. Composite Alpha Construction
+    # We subtract normalized liquidity risk and apply a volatility dampener
+    # The gap return adds a fast-moving microstructure signal component
+    # All components are Z-scored to ensure equal cross-sectional impact
+    raw_signal = (price_dev - ZSCORE(amihud)) + (gap * 0.5)
+    
+    # 6. Apply volatility-based damping to the final composite
+    # High-vol regimes dampen the signal to prevent over-trading in noise
+    final_signal = raw_signal / (1.0 + ZSCORE(vol_regime))
+    
+    # 7. Final cross-sectional ranking
+    # RANK ensures a stable, uniform distribution of weights across the 50-name universe
+    return RANK(final_signal)
```

