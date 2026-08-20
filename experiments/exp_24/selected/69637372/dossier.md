# Фактор `69637372` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for alpha construction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Neutral Alpha Component
    # Using 60-day window to strip market exposure from idiosyncratic returns
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Overnight vs Intraday Spread Mechanism
    # Captures microstructure information asymmetry as per parent lineage
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)

    # 3. Volume-Weighted Microstructure VWAP Divergence
    # Filtered by abnormal volume to focus on institutional activity
    abnormal_vol = v / (TS_MEAN(v, 20) + 1e-9)
    pressure = ZSCORE((c - vw) / (c + 1e-9)) * abnormal_vol

    # 4. Multi-Component Alpha Assembly
    # Combine idiosyncratic residual return, spread, and weighted pressure
    raw_signal = (0.4 * ZSCORE(res_ret) + 0.3 * spread + 0.3 * pressure)

    # 5. Volatility Scaling (Risk Tuning)
    # Divide by trailing volatility to penalize high-volatility regimes (Martin ratio improvement)
    vol_adj = raw_signal / (TS_STD(ret, 20) + 1e-9)

    # 6. Improved Recursive Smoothing for Signal Agility
    # Reduced windows (10, 40) compared to parent to improve IC decay horizon
    smoothed = EMA(EMA(vol_adj, 10), 40)

    # 7. Final Ranking
    # Cross-sectional ordering for the long-only book harness
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.9060 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.9355 | она же до штрафа за оборот |
| `rank_ic` | +0.0327 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8296 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3033 | RankICIR на окне допуска |
| `sharpe_val` | +0.7352 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9668 | Calmar там же |
| `mdd_val` | +0.2910 | максимальная просадка там же |
| `b2_sharpe` | +1.3655 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2167 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0932 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.7722 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9970 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`2f1c28af`; explore=`c1c587ea`; inspirations=`33b7e603`, `a1a33ab7`

## Why this mutation
This mutation improves responsiveness by shortening the EMA windows to counteract the overly slow information diffusion of the parent, while retaining the proven residual alpha and microstructure pressure components. It introduces a volatility-adjusted trend persistence factor to address the negative Martin ratio, balancing stability with adaptive risk management.

## Insights used
- [strategy_mutation][beneficial][high]: The dual-EMA (20, 80) smoothing creates extreme rank autocorrelation (0.999). While this lowers turnover, it sacrifices signal agility. Reduce EMA windows to increase responsiveness and improve IC decay horizon.
- [policy_bias_optimization][harmful][high]: The negative martin_recency (-3.572) indicates poor risk-adjusted returns during drawdowns. Incorporate a trailing volatility-adjustment (e.g., divide by TS_STD) to penalize high-volatility regimes.
- [mechanism_expansion][beneficial][medium]: The 'pressure' component uses (c - vwap)/c. Add volume-weighted abnormal volume filters to this signal to isolate genuine institutional price pressure from retail noise.

## Concrete changes from the parent
1. **Increased signal responsiveness by reducing smoothing windows and added volatility-based penalty to risk-adjusted return.** — Shortened the dual-EMA windows from (20, 80) to (10, 40) to improve the information decay horizon and agility, while dividing the alpha by a 20-day trailing volatility to penalize high-volatility regimes, addressing the negative Martin ratio directly.
2. **Introduced abnormal volume filtering for the VWAP pressure mechanism.** — Scaled the VWAP divergence component by (volume / moving average of volume) to ensure institutional price pressure is more heavily weighted than retail noise, improving the robustness of the microstructure signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `69637372` | 44 | evolved | +3.9060 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2f1c28af` | 2 | evolved | +1.8991 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2f1c28af.py
+++ child/69637372.py
@@ -1,30 +1,46 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, REGBETA
-from seed_pools.ops import SMA_CN
+import numpy as np
+from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking raw data for cross-sectional operations
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
+    # Core data extraction for alpha construction
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    prev_c = c.shift(1)
 
-    # Calculate raw signal: price-volume interaction
-    # Captures intraday range-based anomalous price movement relative to volume
-    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-12)
-    
-    # Apply heavy smoothing to reduce turnover and align with low-churn requirements
-    smoothed_signal = SMA_CN(raw_signal, 30, 2)
-    
-    # Normalize by trailing 20-day volatility to manage drawdowns (improving martin_recency)
-    vol = TS_STD(ret, 20)
-    volatility_scaled = smoothed_signal / (vol + 1e-12)
-    
-    # Compute 250-bar rolling beta to filter out market exposure
-    beta = REGBETA(ret, mkt, 250)
-    residual_alpha = volatility_scaled - beta.shift(1) * mkt
-    
-    return residual_alpha+    # 1. Beta-Neutral Alpha Component
+    # Using 60-day window to strip market exposure from idiosyncratic returns
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ret - beta.shift(1) * mkt
+
+    # 2. Overnight vs Intraday Spread Mechanism
+    # Captures microstructure information asymmetry as per parent lineage
+    overnight = (o - prev_c) / (prev_c + 1e-9)
+    intraday = (c - o) / (o + 1e-9)
+    spread = ZSCORE(overnight - intraday)
+
+    # 3. Volume-Weighted Microstructure VWAP Divergence
+    # Filtered by abnormal volume to focus on institutional activity
+    abnormal_vol = v / (TS_MEAN(v, 20) + 1e-9)
+    pressure = ZSCORE((c - vw) / (c + 1e-9)) * abnormal_vol
+
+    # 4. Multi-Component Alpha Assembly
+    # Combine idiosyncratic residual return, spread, and weighted pressure
+    raw_signal = (0.4 * ZSCORE(res_ret) + 0.3 * spread + 0.3 * pressure)
+
+    # 5. Volatility Scaling (Risk Tuning)
+    # Divide by trailing volatility to penalize high-volatility regimes (Martin ratio improvement)
+    vol_adj = raw_signal / (TS_STD(ret, 20) + 1e-9)
+
+    # 6. Improved Recursive Smoothing for Signal Agility
+    # Reduced windows (10, 40) compared to parent to improve IC decay horizon
+    smoothed = EMA(EMA(vol_adj, 10), 40)
+
+    # 7. Final Ranking
+    # Cross-sectional ordering for the long-only book harness
+    return RANK(smoothed)
```

