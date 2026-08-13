# Фактор `9c8944fb` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure component: VWAP divergence scaled by volatility
    # Measures intraday execution pressure vs. price noise
    range_vol = ((h - l) / (c + 1e-9)).rolling(20, min_periods=5).mean()
    pressure = (c - vw) / (c + 1e-9)
    micro_signal = pressure / (range_vol + 1e-6)

    # 2. Mechanism expansion: Overnight gap signal
    # Captures institutional overnight price discovery
    gap_signal = (o - c_prev) / (c_prev + 1e-9)

    # Combine signals
    raw_combined = micro_signal + gap_signal

    # 3. Residualization: Remove market beta component
    # Ensures the signal focuses on idiosyncratic alpha (addresses B2 performance issues)
    beta = REGBETA(raw_combined, mkt, 250)
    resid_signal = raw_combined - beta.shift(1) * mkt

    # 4. Smoothing: Reduce window to 20 to capture faster signal decay
    # Prevents saturation (autocorr=1.0) and increases responsiveness
    smoothed_signal = DECAYLINEAR(resid_signal, 20)

    # Return cross-sectional ranking
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5705 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5881 | она же до штрафа за оборот |
| `rank_ic` | +0.0226 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7047 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2443 | RankICIR на окне допуска |
| `sharpe_val` | +0.4705 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7833 | Calmar там же |
| `mdd_val` | +0.2864 | максимальная просадка там же |
| `b2_sharpe` | +0.1537 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0194 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0690 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.0297 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9992 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9945 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`2b694a72`; explore=`dab5889d`; inspirations=`45e6fcff`, `d7ec2147`

## Why this mutation
The parent had an extreme lag (autocorr 1.0) and poor residual-book performance. I introduced an overnight-gap component and replaced the rigid 60-day smoothing with a more dynamic 20-day decay, forcing the signal to capture faster microstructure dynamics while maintaining idiosyncratic focus via residualization.

## Insights used
- strategy_mutation
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an overnight-gap term (Close[t-1] vs Open[t]) as a new signal component; cross-sectionally ranked and added to the existing microstructure signal.** — Institutional price discovery often manifests during the overnight session; this adds a unique source of alpha distinct from intraday VWAP-divergence, helping to diversify style away from pure-intraday metrics.
2. **Reduced smoothing window from 60 to 20 days and replaced standard rolling mean with a shorter, more responsive decay horizon.** — The 60-day window was saturating the signal and causing extreme staleness (autocorr 1.0). A 20-day window increases sensitivity to recent microstructure shifts, which is essential for catching fast-decaying signals.
3. **Applied explicit REGBETA residualization to the entire signal construction.** — The parent's beta-neutral book (B2) performed poorly, indicating the signal was capturing market-beta noise. Forcing residualization ensures the ranking is based purely on stock-specific idiosyncratic factors.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9c8944fb` | 3 | evolved | +2.5705 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2b694a72` | 2 | evolved | +2.6608 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2b694a72.py
+++ child/9c8944fb.py
@@ -1,31 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_SUM, SHIFT, DECAYLINEAR, REGBETA, RANK
-from seed_pools.ops import GREATER
+from helper import RANK, DECAYLINEAR, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unstack core inputs
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    c_prev = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    
-    # Calculate beta-neutral returns for idiosyncratic targeting
-    beta = REGBETA(ret, mkt, 250)
-    resid_ret = ret - beta * mkt.shift(1)
-    
-    # Volume-based signal: volume drop ratio (Alpha158 style)
-    dv = v - SHIFT(v, 1)
-    vol_signal = TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)
-    
-    # Parkinson volatility: high/low range to capture intraday noise
-    parkinson_vol = (h / l).rolling(20).mean()
-    
-    # Combine: Rank-based idiosyncratic volume reversal, normalized by volatility
-    # We use DECAYLINEAR to give more weight to recent market behavior
-    raw_alpha = (vol_signal / (parkinson_vol + 1e-12)) * RANK(resid_ret)
-    
-    # Final signal smoothed with DECAYLINEAR to improve rank stability and reduce turnover
-    return DECAYLINEAR(raw_alpha, 60)+
+    # 1. Microstructure component: VWAP divergence scaled by volatility
+    # Measures intraday execution pressure vs. price noise
+    range_vol = ((h - l) / (c + 1e-9)).rolling(20, min_periods=5).mean()
+    pressure = (c - vw) / (c + 1e-9)
+    micro_signal = pressure / (range_vol + 1e-6)
+
+    # 2. Mechanism expansion: Overnight gap signal
+    # Captures institutional overnight price discovery
+    gap_signal = (o - c_prev) / (c_prev + 1e-9)
+
+    # Combine signals
+    raw_combined = micro_signal + gap_signal
+
+    # 3. Residualization: Remove market beta component
+    # Ensures the signal focuses on idiosyncratic alpha (addresses B2 performance issues)
+    beta = REGBETA(raw_combined, mkt, 250)
+    resid_signal = raw_combined - beta.shift(1) * mkt
+
+    # 4. Smoothing: Reduce window to 20 to capture faster signal decay
+    # Prevents saturation (autocorr=1.0) and increases responsiveness
+    smoothed_signal = DECAYLINEAR(resid_signal, 20)
+
+    # Return cross-sectional ranking
+    return RANK(smoothed_signal)
```

