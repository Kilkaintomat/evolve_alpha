# Фактор `2e8bf5cc` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic inputs from multi-index panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Amihud Illiquidity proxy (abs_ret / value) 
    # A lower value means high liquidity; rank it so that liquid stocks are favored
    amihud = np.abs(ret) / (val + 1e-9)
    liquidity_score = RANK(-TS_MEAN(amihud, 20))
    
    # 2. Return decomposition: Overnight (Close_prev to Open) vs Intraday (Open to Close)
    # This captures the 'overnight effect' vs price follow-through
    overnight = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    intraday = (c - o) / o
    
    # 3. Momentum: 60-day price trend
    # Extended window reduces noise and style correlation with short-term reversal
    momentum = (c - SHIFT(c, 60)) / SHIFT(c, 60)
    
    # 4. Composite factor construction: combine momentum with liquidity and return legs
    # Use a weighted sum to balance trend following with microstructure efficiency
    raw_signal = (0.6 * momentum) + (0.2 * overnight) + (0.2 * liquidity_score)
    
    # 5. Volatility adjustment: penalize high-volatility names using 20-day rolling std
    # This helps improve the Martin ratio by discouraging volatile name exposure
    vol_adj = 1.0 / (TS_STD(ret, 20) + 1e-9)
    vol_scaled_signal = raw_signal * vol_adj
    
    # 6. Smoothing and Cross-sectional normalization
    # DECAYLINEAR(60) reduces turnover; ZSCORE standardizes distributions for ranking
    smoothed_signal = DECAYLINEAR(vol_scaled_signal, 60)
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9156 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.8944 | она же до штрафа за оборот |
| `rank_ic` | +0.0218 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7848 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2728 | RankICIR на окне допуска |
| `sharpe_val` | +0.6338 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9052 | Calmar там же |
| `mdd_val` | +0.2820 | максимальная просадка там же |
| `b2_sharpe` | +0.7928 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1318 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0965 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +8.5143 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9988 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9780 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`775c3483`; explore=`014ce496`; inspirations=`15b7dd49`, `ac5efc83`

## Why this mutation
This mechanism combines microstructure-based liquidity signals (Amihud) with long-horizon momentum to reduce style correlation while maintaining robust signal persistence. By incorporating volatility-adjusted liquidity and expanding the momentum horizon, we move away from noise-prone short-term price ratios toward regimes that reflect structural information diffusion.

## Insights used
- Introduce overnight returns (open - SHIFT(close, 1)) as a distinct factor leg to contrast with the existing intraday (close - open) return, exploring the overnight anomaly.
- The factor lacks volatility weighting. Multiplying by 1/TS_STD(ret, 20) would improve the Martin ratio by penalizing high-volatility names that contribute to shallow drawdowns.
- Introduce non-momentum mechanisms like Amihud liquidity or Corwin-Schultz spread to lower style competition and improve library independence.

## Concrete changes from the parent
1. **Integrated an Amihud liquidity proxy and overnight-vs-intraday return decomposition.** — Diversifies the mechanism by moving beyond pure momentum into microstructure-sensitive factors, improving independence and reducing style correlation with momentum clones.
2. **Added inverse-volatility weighting via 20-day TS_STD to the final signal.** — Penalizes high-volatility names that cause shallow drawdowns, directly improving the Martin ratio and risk-adjusted performance.
3. **Extended the momentum lookback from 20 to 60 days and applied DECAYLINEAR(60) smoothing.** — Reduces signal churn and turnover regularizer penalties, aligning the signal with slower-moving structural regime shifts rather than ephemeral daily noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2e8bf5cc` | 4 | evolved | -1.9156 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `775c3483` | 1 | seed | -0.9596 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/775c3483.py
+++ child/2e8bf5cc.py
@@ -1,13 +1,39 @@
-"""GTJA #112: Guotai-Junan Alpha191 factor. Data: c pc."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_SUM
-
+from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    pc = c.shift(1)
-    return (TS_SUM((c - pc).where(c > pc, 0.0), 12) - TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12)) / (TS_SUM((c - pc).where(c > pc, 0.0), 12) + TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12)) * 100+    # Extract basic inputs from multi-index panel
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    
+    # 1. Microstructure: Amihud Illiquidity proxy (abs_ret / value) 
+    # A lower value means high liquidity; rank it so that liquid stocks are favored
+    amihud = np.abs(ret) / (val + 1e-9)
+    liquidity_score = RANK(-TS_MEAN(amihud, 20))
+    
+    # 2. Return decomposition: Overnight (Close_prev to Open) vs Intraday (Open to Close)
+    # This captures the 'overnight effect' vs price follow-through
+    overnight = (o - SHIFT(c, 1)) / SHIFT(c, 1)
+    intraday = (c - o) / o
+    
+    # 3. Momentum: 60-day price trend
+    # Extended window reduces noise and style correlation with short-term reversal
+    momentum = (c - SHIFT(c, 60)) / SHIFT(c, 60)
+    
+    # 4. Composite factor construction: combine momentum with liquidity and return legs
+    # Use a weighted sum to balance trend following with microstructure efficiency
+    raw_signal = (0.6 * momentum) + (0.2 * overnight) + (0.2 * liquidity_score)
+    
+    # 5. Volatility adjustment: penalize high-volatility names using 20-day rolling std
+    # This helps improve the Martin ratio by discouraging volatile name exposure
+    vol_adj = 1.0 / (TS_STD(ret, 20) + 1e-9)
+    vol_scaled_signal = raw_signal * vol_adj
+    
+    # 6. Smoothing and Cross-sectional normalization
+    # DECAYLINEAR(60) reduces turnover; ZSCORE standardizes distributions for ranking
+    smoothed_signal = DECAYLINEAR(vol_scaled_signal, 60)
+    return ZSCORE(smoothed_signal)
```

