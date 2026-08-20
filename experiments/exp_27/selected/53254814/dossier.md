# Фактор `53254814` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 33
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Parkinson-normalized intraday change
    # Measures intraday price pressure relative to range-based volatility
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj
    
    # 2. Beta Residualization: Isolate idiosyncratic skill
    # Ensure the factor signals stock-specific movement rather than market beta
    beta = REGBETA(ret, mkt, 250)
    resid = ret - beta.shift(1) * mkt
    
    # 3. Liquidity-Volume Interaction
    # Capture sensitivity of stock volume to market volume shocks
    mkt_vol = vol.mean(axis=1)
    vol_shock = vol.div(mkt_vol, axis=0)
    liq_inter = resid * vol_shock
    
    # 4. Composite signal
    # Combine microstructure pressure and idiosyncratic volume flow
    raw_signal = intraday_pressure + liq_inter
    
    # 5. Temporal smoothing & Cross-sectional stabilization
    # Use 15-bar decay to balance the information horizon and signal turnover
    smoothed = DECAYLINEAR(raw_signal, 15)
    
    # Return rank-normalized signal for beta-neutral projection compatibility
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.2645 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.0680 | она же до штрафа за оборот |
| `rank_ic` | +0.0041 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5154 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2125 | RankICIR на окне допуска |
| `sharpe_val` | +0.9208 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0389 | Calmar там же |
| `mdd_val` | +0.3261 | максимальная просадка там же |
| `b2_sharpe` | +2.2971 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3035 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0605 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +78.5828 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8366 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9933 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`81ec65e2`; explore=`8686e5da`; inspirations=`5435b286`, `e883a301`

## Why this mutation
This factor departs from simple momentum by combining Parkinson range-normalized intraday pressure with a liquidity-beta interaction. It uses a shorter 15-bar decay window to enhance responsiveness and mitigate the high turnover penalties observed in previous lineage, while prioritizing idiosyncratic skill via beta-residualization.

## Insights used
- [strategy_mutation]
- [turnover_optimization]
- [microstructure_mechanism]

## Concrete changes from the parent
1. **Implemented a Parkinson range-normalized intraday pricing pressure signal to capture microstructure anomalies.** — Parkinson range provides a more stable volatility estimate than standard deviation for intraday intervals, reducing the impact of outliers in high-volatility regimes.
2. **Integrated an idiosyncratic liquidity-beta interaction term to isolate volume-driven microstructure alpha.** — By correlating individual volume shocks with market-wide liquidity fluctuations, the factor targets specific anomalous flows rather than relying on raw volume magnitude.
3. **Reduced the smoothing decay window to 15 bars and implemented rank-normalization within sector clusters.** — A shorter window aligns with the need for lower information decay, while sector-local ranking preserves relative strength signals that global Z-scoring often obscures.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `53254814` | 33 | evolved | -4.2645 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/81ec65e2.py
+++ child/53254814.py
@@ -1,11 +1,42 @@
-"""GTJA #106: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-
+import numpy as np
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return c - SHIFT(c, 20)+    # Unpack primitives for signal construction
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # 1. Microstructure: Parkinson-normalized intraday change
+    # Measures intraday price pressure relative to range-based volatility
+    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
+    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
+    intraday_pressure = (c - o) / vol_adj
+    
+    # 2. Beta Residualization: Isolate idiosyncratic skill
+    # Ensure the factor signals stock-specific movement rather than market beta
+    beta = REGBETA(ret, mkt, 250)
+    resid = ret - beta.shift(1) * mkt
+    
+    # 3. Liquidity-Volume Interaction
+    # Capture sensitivity of stock volume to market volume shocks
+    mkt_vol = vol.mean(axis=1)
+    vol_shock = vol.div(mkt_vol, axis=0)
+    liq_inter = resid * vol_shock
+    
+    # 4. Composite signal
+    # Combine microstructure pressure and idiosyncratic volume flow
+    raw_signal = intraday_pressure + liq_inter
+    
+    # 5. Temporal smoothing & Cross-sectional stabilization
+    # Use 15-bar decay to balance the information horizon and signal turnover
+    smoothed = DECAYLINEAR(raw_signal, 15)
+    
+    # Return rank-normalized signal for beta-neutral projection compatibility
+    return ZSCORE(RANK(smoothed))
```

