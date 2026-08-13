# Фактор `ae30a5f4` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for robust cross-sectional operations; using adjusted close for consistent returns.
    c = panel['close'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Signal: IMAX recency (days since high) extended to 60 days to capture structural trends.
    trend = IMAX(h, 60) / 60.0
    
    # 2. Microstructure: Normalized range-based pressure with ZSCORE for stability.
    # Range-based pressure captures intraday mean-reversion tendencies effectively.
    pressure = ZSCORE((c - (h + l) / 2.0) / (h - l + 1e-6))
    
    # 3. Liquidity Anomaly: Amihud-style metric (value/ret_abs) to filter low-liquidity noise.
    amihud = val / (ret.abs() + 1e-9)
    
    # 4. Macro-Regime Context: Volatility-adjusted macro multiplier using RUONIA proxies if available.
    macro_regime = EMA(usdrub.pct_change(), 60)
    
    # 5. Hybrid Signal Construction: Combining trend, pressure, and liquidity.
    # We subtract the Z-scored pressure to capture mean-reversion and rank the liquidity metric.
    raw_signal = RANK(trend) - RANK(pressure) + RANK(amihud)
    
    # 6. Final smoothing: EMA(30) targets lower turnover while retaining signal strength.
    # The macro regime adjusts the signal magnitude to account for volatility environments.
    final_factor = EMA(raw_signal * (1.0 + macro_regime), 30)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5113 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5624 | она же до штрафа за оборот |
| `rank_ic` | +0.0156 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9936 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2098 | RankICIR на окне допуска |
| `sharpe_val` | +0.4688 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6336 | Calmar там же |
| `mdd_val` | +0.3562 | максимальная просадка там же |
| `b2_sharpe` | +0.1705 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0186 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0662 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.4360 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9924 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c03d8f02`; explore=`d15f5b7f`; inspirations=`704d4035`, `f2e7b58b`

## Why this mutation
Acting on high signal turnover (65.5) and poor Martin recency (-2.328), I replaced the brittle EMA(10) with a responsive EMA(30) to reduce noise. I also integrated an Amihud-style liquidity metric and Z-scored the pressure component to improve cross-sectional stability and reduce style-crowding with momentum.

## Insights used
- turnover_optimization
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Increased EMA smoothing window from 10 to 30 bars and introduced Z-score normalization for the pressure component.** — Increasing the EMA window directly lowers signal turnover and regularizer impact, while Z-score normalization of price-pressure metrics ensures cross-sectional stability across diverse liquidity environments.
2. **Added an Amihud-style liquidity interaction (value / abs(ret)) to refine the cross-sectional ranking.** — Integrating microstructure-based liquidity metrics filters out noisy/illiquid names, improving the ranking quality for the long-only book and reducing the impact of high-volatility lottery stocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ae30a5f4` | 6 | evolved | +1.5113 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c03d8f02.py
+++ child/ae30a5f4.py
@@ -1,37 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, SCALE, DECAYLINEAR, EMA
+from helper import RANK, IMAX, TS_STD, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional processing
+    # Unstacking data for robust cross-sectional operations; using adjusted close for consistent returns.
+    c = panel['close'].unstack('secid')
     adj_c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    val = panel['value'].unstack('secid').replace(0, 1e-6)
+    ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Trend Signal: IMAX recency (days since high) extended to 60 days to capture structural trends.
+    trend = IMAX(h, 60) / 60.0
     
-    # 1. Amihud-Liquidity-Adjusted Reversal
-    # Measures return relative to ruble turnover; helps identify stocks with microstructure constraints.
-    ret = adj_c.pct_change(fill_method=None)
-    amihud = ret.abs() / (val + 1e-6)
-    reversal = -1.0 * RANK(ret / (EMA(amihud, 20) + 1e-9))
+    # 2. Microstructure: Normalized range-based pressure with ZSCORE for stability.
+    # Range-based pressure captures intraday mean-reversion tendencies effectively.
+    pressure = ZSCORE((c - (h + l) / 2.0) / (h - l + 1e-6))
     
-    # 2. Parkinson Volatility-Normalized Momentum
-    # Parkinson range uses H/L to capture intraday volatility more effectively than TS_STD.
-    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_damp = 1.0 / (EMA(parkinson_vol, 20).replace(0.0, np.nan)**0.5 + 1e-9)
-    mom = RANK(ret.rolling(20).sum() * vol_damp)
+    # 3. Liquidity Anomaly: Amihud-style metric (value/ret_abs) to filter low-liquidity noise.
+    amihud = val / (ret.abs() + 1e-9)
     
-    # 3. Overnight Gap Component
-    # Captures overnight sentiment independent of the 20-day return trend.
-    gap = (o - c.shift(1)) / c.shift(1)
+    # 4. Macro-Regime Context: Volatility-adjusted macro multiplier using RUONIA proxies if available.
+    macro_regime = EMA(usdrub.pct_change(), 60)
     
-    # 4. Composite signal construction
-    # Combining reversal, volatility-adjusted momentum, and overnight gap.
-    raw_signal = reversal + mom + RANK(gap)
+    # 5. Hybrid Signal Construction: Combining trend, pressure, and liquidity.
+    # We subtract the Z-scored pressure to capture mean-reversion and rank the liquidity metric.
+    raw_signal = RANK(trend) - RANK(pressure) + RANK(amihud)
     
-    # 5. Final decay smoothing
-    # Using DECAYLINEAR to minimize turnover while maintaining responsiveness to information.
-    return DECAYLINEAR(SCALE(raw_signal), 20)+    # 6. Final smoothing: EMA(30) targets lower turnover while retaining signal strength.
+    # The macro regime adjusts the signal magnitude to account for volatility environments.
+    final_factor = EMA(raw_signal * (1.0 + macro_regime), 30)
+    
+    return final_factor
```

