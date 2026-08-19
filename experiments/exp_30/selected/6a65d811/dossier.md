# Фактор `6a65d811` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt = panel["mkt_ret"].unstack("secid")
    vol = panel["volume"].unstack("secid")
    
    # Calculate beta to residualize returns
    beta = REGBETA(ret, mkt, 250)
    beta_lagged = beta.shift(1)
    
    # Create beta-neutral return to focus on stock-specific alpha
    residual_ret = ret - beta_lagged * mkt
    
    # Use volume-weighted volatility as a liquidity-sensitive feature
    # This captures structural microstructure anomalies instead of pure price variance
    vol_feat = TS_STD(residual_ret, 50) * ZSCORE(vol.rolling(50).median())
    
    # Apply a continuous cross-sectional rank to stabilize the signal
    # Using RANK directly on the volatility-liquidity interaction
    return RANK(vol_feat)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1067 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3320 | она же до штрафа за оборот |
| `rank_ic` | +0.0033 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.0122 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1113 | RankICIR на окне допуска |
| `sharpe_val` | +0.8263 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5155 | Calmar там же |
| `mdd_val` | +0.2796 | максимальная просадка там же |
| `b2_sharpe` | -0.9828 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.3394 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0024 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +175.4844 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9936 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7709 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`82579af3`; inspirations=`f409f5c4`, `0ab675f1`

## Why this mutation
I am combining the volatility-structure approach of Parent 1 with liquidity-based microstructure mechanisms to improve alpha capture and reduce beta-exposure. By residualizing the returns and introducing a volume-price interaction, the factor becomes both more stable and less reliant on market beta.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_change][neutral][high]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Beta-neutralize price series and replace raw volatility with a volume-weighted microstructure metric.** — Subtracting the market beta removes broad-market noise (fixing the negative B2 metrics), while volume-weighting provides a liquidity-based anomaly that is more robust than pure price volatility.
2. **Transition from binary conditional logic to a continuous normalized cross-sectional rank.** — Continuous signals improve the RankIC by allowing for finer differentiation between names, reducing the negative impact of discontinuous binary thresholding found in the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6a65d811` | 2 | evolved | -0.1067 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c0574e5b.py
+++ child/6a65d811.py
@@ -1,12 +1,25 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import RANK, TS_STD, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Unstacking columns to wide format for cross-sectional operations
     c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    ret = panel["ret"].unstack("secid")
+    mkt = panel["mkt_ret"].unstack("secid")
+    vol = panel["volume"].unstack("secid")
+    
+    # Calculate beta to residualize returns
+    beta = REGBETA(ret, mkt, 250)
+    beta_lagged = beta.shift(1)
+    
+    # Create beta-neutral return to focus on stock-specific alpha
+    residual_ret = ret - beta_lagged * mkt
+    
+    # Use volume-weighted volatility as a liquidity-sensitive feature
+    # This captures structural microstructure anomalies instead of pure price variance
+    vol_feat = TS_STD(residual_ret, 50) * ZSCORE(vol.rolling(50).median())
+    
+    # Apply a continuous cross-sectional rank to stabilize the signal
+    # Using RANK directly on the volatility-liquidity interaction
+    return RANK(vol_feat)
```

