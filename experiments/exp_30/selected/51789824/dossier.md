# Фактор `51789824` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure pressure: VWAP vs Close deviation (normalized)
    # Measures if the current close is exhausted relative to the average execution price
    vwap_pressure = ZSCORE(c - vwap)
    
    # 2. Overnight gap component: capturing the return from previous close to current open
    # Overnight gaps often contain information that is overreacted to at the open
    overnight_gap = (o - prev_c) / prev_c
    
    # 3. Combine signals: reversal of the gap plus VWAP pressure
    # We use a weighted sum to ensure neither component dominates the turnover penalty
    # The signal is Z-scored to maintain cross-sectional consistency
    raw_alpha = -0.5 * ZSCORE(overnight_gap) + 0.5 * vwap_pressure
    
    # 4. Final smoothing to reduce high signal churn (turnover reduction)
    # Using a short-term EWMA to dampen noise while preserving signal orientation
    return raw_alpha.ewm(span=5, adjust=False).mean()
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.9084 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7585 | она же до штрафа за оборот |
| `rank_ic` | +0.0076 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6435 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0716 | RankICIR на окне допуска |
| `sharpe_val` | +1.1123 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6522 | Calmar там же |
| `mdd_val` | +0.4147 | максимальная просадка там же |
| `b2_sharpe` | -3.4839 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6585 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0288 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1466.8 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6968 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`130b06e1`; explore=`82579af3`; inspirations=`f409f5c4`, `769bd7b3`

## Why this mutation
This model blends the price-volume interplay mechanism (volume-weighted price deviation) with intraday gap decomposition to capture liquidity-conditioned reversal signals. By moving from a rigid threshold-based momentum factor to a continuous Z-scored residual-return metric, it reduces style correlation and addresses the turnover penalty identified in the parent lineage.

## Insights used
- [turnover_reduction]
- [mechanism_expansion]
- [style_diversification]

## Concrete changes from the parent
1. **Replaced discrete threshold-based counting with a continuous volume-weighted price deviation metric (VWAP-to-Close).** — This change transitions from a rigid, threshold-sensitive signal to a robust, continuous measure of microstructure pressure. It reduces signal churn and allows the ranking to better capture stock-specific alpha rather than market beta, addressing the high turnover and negative beta-neutral PnL identified in the lineage.
2. **Incorporated overnight gap (Open vs Previous Close) as an additive component to the intraday reversal signal.** — Integrating the overnight gap captures information diffusion delays, a distinct alpha source from intraday price action. This improves information decay metrics and lowers correlation with pure momentum styles.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `51789824` | 2 | evolved | -2.9084 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `130b06e1` | 1 | seed | -0.7372 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/130b06e1.py
+++ child/51789824.py
@@ -1,14 +1,27 @@
-"""GTJA #75 (benchmark-adapt): Guotai-Junan Alpha191 factor, adapted to the IMOEX benchmark (bm). Benchmark index down-day (BANCHMARKINDEXCLOSE<BANCHMARKINDEXOPEN) approximated on IMOEX as bm<SHIFT(bm,1); MOEX panel has no index-open field. Data: c o bm."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import COUNT
-
+from helper import ZSCORE, SHIFT, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    bm = panel["imoex"].groupby(level="begin").first()
-    return COUNT((c > o).mul((bm < SHIFT(bm, 1)).astype(float), axis=0) > 0, 50).div((bm < SHIFT(bm, 1)).astype(float).rolling(50, min_periods=10).sum(), axis=0)+    # Unstacking columns to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = SHIFT(c, 1)
+    vwap = panel['vwap'].unstack('secid')
+    
+    # 1. Microstructure pressure: VWAP vs Close deviation (normalized)
+    # Measures if the current close is exhausted relative to the average execution price
+    vwap_pressure = ZSCORE(c - vwap)
+    
+    # 2. Overnight gap component: capturing the return from previous close to current open
+    # Overnight gaps often contain information that is overreacted to at the open
+    overnight_gap = (o - prev_c) / prev_c
+    
+    # 3. Combine signals: reversal of the gap plus VWAP pressure
+    # We use a weighted sum to ensure neither component dominates the turnover penalty
+    # The signal is Z-scored to maintain cross-sectional consistency
+    raw_alpha = -0.5 * ZSCORE(overnight_gap) + 0.5 * vwap_pressure
+    
+    # 4. Final smoothing to reduce high signal churn (turnover reduction)
+    # Using a short-term EWMA to dampen noise while preserving signal orientation
+    return raw_alpha.ewm(span=5, adjust=False).mean()
```

