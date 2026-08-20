# Фактор `9ff08546` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing data for microstructure and momentum analysis
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Component: Corwin-Schultz spread proxy
    # Captures liquidity frictions which are independent of price momentum
    hl_ratio = (np.log(high / low)**2)
    spread = hl_ratio.rolling(20).mean()
    
    # 2. Momentum Component: 252-day price change to capture slow structural trends
    momentum = (close / close.shift(252)) - 1
    
    # 3. Liquidity-conditioned signal
    # The spread interacts with momentum to isolate friction-driven trend persistence
    raw_signal = momentum / (spread + 1e-6)
    
    # 4. Smoothing: 180-bar DECAYLINEAR to suppress noise and lower signal turnover
    # This matches institutional holding periods and reduces turnover regularizer penalty
    smoothed = DECAYLINEAR(raw_signal, 180)
    
    # 5. Final output: ZSCORE normalization preserves relative signal strength
    # This is more robust for beta-neutral projection than simple ordinal RANK
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1028 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.0932 | она же до штрафа за оборот |
| `rank_ic` | +0.0131 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9294 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2638 | RankICIR на окне допуска |
| `sharpe_val` | +0.1398 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6775 | Calmar там же |
| `mdd_val` | +0.2270 | максимальная просадка там же |
| `b2_sharpe` | +1.5312 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1806 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0544 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3.8257 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8369 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`6ce2197e`; explore=`1d67e6ca`; inspirations=`04060a15`, `613ded6d`

## Why this mutation
Combining microstructure features (Corwin-Schultz spread) with volatility-normalized momentum to capture liquidity-driven alpha while maintaining stability. The use of ZSCORE instead of RANK preserves relative strength information, and the extended DECAYLINEAR window addresses high signal turnover, aligning with parent 2's potential while correcting its responsiveness issues.

## Insights used
- The current factor (SLOPE of mean close) is a high-correlation momentum clone (style_max_corr=0.81). It captures slow trends but overlaps with existing momentum factors, causing library crowding.
- Factor lacks microstructure features. Introduce 'Corwin-Schultz' spread or 'Amihud' liquidity ratio to supplement momentum/reversal signals, as style_max_corr is neutral (0.495).
- Signal turnover (42.9) is excessive. Current smoothing (DECAYLINEAR 60) is insufficient to constrain rank churn. Increase DECAYLINEAR window to 120-180 to reduce turnover regularizer penalty.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy as a microstructure signal; specifically calculated using rolling mean of log-squared high/low ratios.** — Microstructure frictions provide non-price information that reduces correlation with traditional momentum factors, addressing the 'style_max_corr' crowding issue.
2. **Increased signal smoothing window from 60 to 180 bars using DECAYLINEAR; switched final output normalization from RANK to ZSCORE.** — Smoothing reduces signal turnover and regularizer penalties (improving Martin ratio), while ZSCORE preserves the relative strength of alpha across the cross-section compared to the ordinal RANK.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9ff08546` | 11 | evolved | -3.1028 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6ce2197e` | 1 | seed | +1.4195 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6ce2197e.py
+++ child/9ff08546.py
@@ -1,12 +1,30 @@
-"""GTJA #147: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-from seed_pools.ops import SLOPE_T
-
+import numpy as np
+from helper import ZSCORE, RANK, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SLOPE_T(TS_MEAN(c, 12), 12)+    # Extract pricing data for microstructure and momentum analysis
+    close = panel['close'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    
+    # 1. Microstructure Component: Corwin-Schultz spread proxy
+    # Captures liquidity frictions which are independent of price momentum
+    hl_ratio = (np.log(high / low)**2)
+    spread = hl_ratio.rolling(20).mean()
+    
+    # 2. Momentum Component: 252-day price change to capture slow structural trends
+    momentum = (close / close.shift(252)) - 1
+    
+    # 3. Liquidity-conditioned signal
+    # The spread interacts with momentum to isolate friction-driven trend persistence
+    raw_signal = momentum / (spread + 1e-6)
+    
+    # 4. Smoothing: 180-bar DECAYLINEAR to suppress noise and lower signal turnover
+    # This matches institutional holding periods and reduces turnover regularizer penalty
+    smoothed = DECAYLINEAR(raw_signal, 180)
+    
+    # 5. Final output: ZSCORE normalization preserves relative signal strength
+    # This is more robust for beta-neutral projection than simple ordinal RANK
+    return ZSCORE(smoothed)
```

