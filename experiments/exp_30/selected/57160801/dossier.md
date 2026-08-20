# Фактор `57160801` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # Overnight gap return (previous close to open)
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday momentum (open to current close)
    intraday_ret = (c / o) - 1
    
    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
    pressure = (c / v) - 1
    
    # Combined alpha: combine overnight gap reversal and intraday pressure
    # We inverse the components to capture reversal dynamics
    raw_alpha = - (overnight_ret + intraday_ret + pressure)
    
    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
    smoothed_alpha = EMA(raw_alpha, 20)
    
    # Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3992 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.8766 | она же до штрафа за оборот |
| `rank_ic` | +0.0188 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +14.3226 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2092 | RankICIR на окне допуска |
| `sharpe_val` | +0.0745 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0226 | Calmar там же |
| `mdd_val` | +0.4505 | максимальная просадка там же |
| `b2_sharpe` | -3.1972 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6923 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0149 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +910.2987 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8818 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`f409f5c4`; inspirations=`82579af3`, `c0574e5b`

## Why this mutation
This factor synthesizes a liquidity-sensitive price-volume interplay mechanism (intraday price pressure) with a structural overnight-intraday decomposition to capture alpha while lowering style correlation. By smoothing the signal with EMA and normalizing cross-sectionally, we address the turnover and stability issues identified in the parent lineage.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_shift][beneficial][medium]
- [signal_decomposition][beneficial][medium]

## Concrete changes from the parent
1. **Implemented intraday vs. overnight return decomposition and VWAP-to-Close pressure.** — Exploiting the discrepancy between overnight gaps and intraday momentum improves alpha generation beyond simple price trends, while comparing Close to VWAP captures liquidity-driven reversal signals common in MOEX.
2. **Applied exponential smoothing (EMA) and cross-sectional Z-score normalization.** — Smoothing reduces signal noise and transaction costs (turnover), while Z-scoring improves cross-sectional rank stability, directly addressing the turnover and RankIC stability issues.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `57160801` | 2 | evolved | -0.3992 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/130b06e1.py
+++ child/57160801.py
@@ -1,14 +1,28 @@
-"""GTJA #75 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. Data: c o bm."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import COUNT
-
+from helper import ZSCORE, EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    bm = panel["imoex"].groupby(level="begin").first()
-    return COUNT((c > o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0) > 0, 50).div((bm < SHIFT(bm, 1)).astype(float).rolling(50, min_periods=10).sum(), axis=0)+    # Unstacking columns to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    
+    # Overnight gap return (previous close to open)
+    overnight_ret = (o / SHIFT(c, 1)) - 1
+    # Intraday momentum (open to current close)
+    intraday_ret = (c / o) - 1
+    
+    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
+    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
+    pressure = (c / v) - 1
+    
+    # Combined alpha: combine overnight gap reversal and intraday pressure
+    # We inverse the components to capture reversal dynamics
+    raw_alpha = - (overnight_ret + intraday_ret + pressure)
+    
+    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
+    smoothed_alpha = EMA(raw_alpha, 20)
+    
+    # Final cross-sectional normalization for stable rankings
+    return ZSCORE(smoothed_alpha)
```

