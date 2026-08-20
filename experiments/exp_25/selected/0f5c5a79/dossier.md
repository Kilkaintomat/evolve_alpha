# Фактор `0f5c5a79` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Price-VWAP divergence (pressure vs value)
    # Normalizing with (c+1e-9) to avoid division by zero.
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal Volume: Liquidity-flow anomaly
    # TS_MEAN(v, 60) gives a baseline for structural liquidity.
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)

    # 3. Overnight Gap: Mean-reversion signal
    # Captures the overnight information decay not present in intraday VWAP.
    gap_signal = o / (c.shift(1) + 1e-9) - 1

    # 4. Additive Alpha Synthesis: Combining rank-normalized signals 
    # Using additive ranking ensures no single signal dominates via skewness.
    alpha_sum = RANK(price_pressure) + RANK(abnormal_vol) - RANK(gap_signal)

    # 5. Smoothing: Persistence enforcement
    # EMA(20) forces the ranking to be more stable, reducing signal turnover.
    # Decaylinear(180) emphasizes longer-term structural conviction over noise.
    smoothed_alpha = DECAYLINEAR(EMA(alpha_sum, 20), 180)

    # 6. Final Ranking: Cross-sectional projection for book selection
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1351 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.1511 | она же до штрафа за оборот |
| `rank_ic` | +0.0202 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2806 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1922 | RankICIR на окне допуска |
| `sharpe_val` | +0.6935 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9301 | Calmar там же |
| `mdd_val` | +0.3077 | максимальная просадка там же |
| `b2_sharpe` | -0.6827 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1183 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0047 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +6.3825 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9993 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`29172755`; explore=`3adc06e7`; inspirations=`b1dcc58a`, `233d70e0`

## Why this mutation
This evolution improves the existing Price-VWAP/Volume interplay by adding an overnight gap-reversal component to capture intraday noise and reducing turnover with a robust EMA-based smoothing. By replacing multiplicative signal interaction with additive Rank-normalized components, we prevent extreme outlier sensitivity while improving stability across diverse market regimes.

## Insights used
- mechanism_expansion
- volatility_filtering
- new_mechanism

## Concrete changes from the parent
1. **Introduced an overnight gap reversal component defined as the ratio of opening to closing prices.** — Overnight price movements often exhibit mean reversion relative to intraday trends. Incorporating this component (Open/Close ratio) adds an independent, non-correlated signal to the existing VWAP-pressure mechanism.
2. **Replaced multiplicative signal combination with an additive Rank-sum approach.** — Multiplicative interaction of signals (e.g., PricePressure * AbnormalVol) often leads to extreme skewness and sensitivity to outliers. Additive Rank-based combination ensures each signal contributes equally to the cross-sectional ordering.
3. **Added a 20-day EMA smoothing pass to the final ranking.** — Enforcing persistence through time-series smoothing reduces daily rebalancing churn, helping lower the signal turnover regularizer penalty and keeping the rank autocorrelation closer to the target 0.9.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0f5c5a79` | 9 | evolved | +0.1351 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `29172755` | 1 | seed | -0.6621 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/29172755.py
+++ child/0f5c5a79.py
@@ -1,23 +1,37 @@
-"""Alpha#88 (Kakushadze 2016): min(rank(decay_linear(((rank(open) + rank(low)) - (rank(high) + rank(close))), 8.06882)), Ts_Rank(decay_linear(correlation(Ts_Rank(close, 8.44728), Ts_Rank(adv60, 20.6966), 8.01266), 6.65053), 2.61957)).
-
-Data: open, close, high, low, value (adv60).
-Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR
-from seed_pools.ops import LESS
-
+import numpy as np
+from helper import RANK, TS_MEAN, DECAYLINEAR, CORR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")  # цены открытия
-    c = panel["close"].unstack("secid")  # цены закрытия
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    lo = panel["low"].unstack("secid")  # внутридневные минимумы
-    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
-    adv60 = TS_MEAN(val, 60)
-    a = RANK(DECAYLINEAR((RANK(o) + RANK(lo)) - (RANK(h) + RANK(c)), 8))
-    b = TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 8), TS_RANK(adv60, 20), 8), 6), 2)
-    return LESS(a, b)  # минимум сглаженной структуры OHLC-рангов и корреляции close/adv+    # Unpack core data for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Microstructure: Price-VWAP divergence (pressure vs value)
+    # Normalizing with (c+1e-9) to avoid division by zero.
+    price_pressure = (c - vwap) / (c + 1e-9)
+
+    # 2. Abnormal Volume: Liquidity-flow anomaly
+    # TS_MEAN(v, 60) gives a baseline for structural liquidity.
+    avg_vol = TS_MEAN(v, 60)
+    abnormal_vol = v / (avg_vol + 1e-9)
+
+    # 3. Overnight Gap: Mean-reversion signal
+    # Captures the overnight information decay not present in intraday VWAP.
+    gap_signal = o / (c.shift(1) + 1e-9) - 1
+
+    # 4. Additive Alpha Synthesis: Combining rank-normalized signals 
+    # Using additive ranking ensures no single signal dominates via skewness.
+    alpha_sum = RANK(price_pressure) + RANK(abnormal_vol) - RANK(gap_signal)
+
+    # 5. Smoothing: Persistence enforcement
+    # EMA(20) forces the ranking to be more stable, reducing signal turnover.
+    # Decaylinear(180) emphasizes longer-term structural conviction over noise.
+    smoothed_alpha = DECAYLINEAR(EMA(alpha_sum, 20), 180)
+
+    # 6. Final Ranking: Cross-sectional projection for book selection
+    return RANK(smoothed_alpha)
```

