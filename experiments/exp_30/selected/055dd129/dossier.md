# Фактор `055dd129` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data fields
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    # Use turnover ratio as a stable liquidity proxy
    vol = panel['turnover'].unstack('secid')
    
    # Estimate rolling beta to isolate idiosyncratic components
    beta = REGBETA(ret, mkt, 250)
    
    # Beta-neutralize returns
    resi_ret = ret - beta.shift(1) * mkt
    
    # Calculate gap as a signal for overnight sentiment
    gap = (o / c.shift(1)) - 1
    
    # Combine idiosyncratic return and gap
    # Use EMA to smooth the signal and reduce churn (lookback ~20 bars)
    raw_signal = EMA(resi_ret + gap, 20)
    
    # Normalize by ranked liquidity to prevent turnover noise
    # RANK() creates a stable divisor range [0, 1]
    liq_adj = RANK(EMA(vol, 60))
    
    # Construct final factor, ZSCORE ensures cross-sectional stationarity
    factor = ZSCORE(raw_signal / (liq_adj + 0.01))
    
    # Return the final ranked signal
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.8181 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2620 | она же до штрафа за оборот |
| `rank_ic` | -0.0026 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -8.5217 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1182 | RankICIR на окне допуска |
| `sharpe_val` | +0.7151 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3296 | Calmar там же |
| `mdd_val` | +0.4436 | максимальная просадка там же |
| `b2_sharpe` | -4.1874 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7237 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0167 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1022.4 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8658 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e01d99ff`; explore=`6fdaac26`; inspirations=`88afc093`, `63cc1482`

## Why this mutation
This mutation preserves the beta-neutral logic of Parent 1 while addressing the severe turnover and liquidity noise identified in the insights. By replacing the raw turnover normalization with a stable, rank-based liquidity metric and introducing a decay-based smoothing mechanism, we aim to lower signal churn and improve the information horizon.

## Insights used
- turnover_optimization
- liquidity_normalization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-volatility volume-based normalization with a ranked liquidity proxy.** — Dividing by raw volume creates extreme noise in the ranking; using a ranked metric ensures the signal remains robust across different market regimes and liquidity states.
2. **Integrated an EMA-based decay mechanism to the input signal to reduce rank turnover.** — The original model had excessive turnover; smoothing the input features with EMA reduces the sensitivity to day-to-day noise, stabilizing the ranking and reducing turnover penalties.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `055dd129` | 3 | evolved | -2.8181 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e01d99ff` | 2 | evolved | -1.1040 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e01d99ff.py
+++ child/055dd129.py
@@ -1,22 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, TS_SUM, REGBETA, ZSCORE, TS_MEAN
+from helper import RANK, REGBETA, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primary data structures for cross-sectional operations
+    # Unstack primary data fields
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    # Use turnover ratio as a stable liquidity proxy
     vol = panel['turnover'].unstack('secid')
-    # Estimate rolling beta to isolate idiosyncratic return components
+    
+    # Estimate rolling beta to isolate idiosyncratic components
     beta = REGBETA(ret, mkt, 250)
-    # Beta-neutralize returns to reduce market-wide PnL dependency
+    
+    # Beta-neutralize returns
     resi_ret = ret - beta.shift(1) * mkt
-    # Calculate overnight gap as a signal of overnight sentiment
+    
+    # Calculate gap as a signal for overnight sentiment
     gap = (o / c.shift(1)) - 1
-    # Combine idiosyncratic return and gap information, scaled by liquidity
-    # We use a 60-bar window for stability to reduce signal turnover
-    signal = TS_MEAN(resi_ret + gap, 60) / (TS_MEAN(vol, 60) + 1e-9)
-    # Rank cross-sectionally to output a continuous, beta-neutral factor
-    return RANK(signal)+    
+    # Combine idiosyncratic return and gap
+    # Use EMA to smooth the signal and reduce churn (lookback ~20 bars)
+    raw_signal = EMA(resi_ret + gap, 20)
+    
+    # Normalize by ranked liquidity to prevent turnover noise
+    # RANK() creates a stable divisor range [0, 1]
+    liq_adj = RANK(EMA(vol, 60))
+    
+    # Construct final factor, ZSCORE ensures cross-sectional stationarity
+    factor = ZSCORE(raw_signal / (liq_adj + 0.01))
+    
+    # Return the final ranked signal
+    return RANK(factor)
```

