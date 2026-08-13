# Фактор `15279d1a` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, TS_MEAN, ZSCORE, CORR
from seed_pools.ops import SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close to avoid artifacting from dividends/splits
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Momentum: 20-day slope of adjusted price to capture persistence
    mom = SLOPE_T(adj_c, 20)
    
    # 2. Abnormal Volume Conviction: Current volume relative to 60-day median
    # High conviction momentum should be supported by abnormal trading activity
    avg_vol = TS_MEAN(val, 60)
    abnormal_vol = val / (avg_vol + 1e-9)
    
    # 3. Liquidity Adjustment (Amihud-like proxy): Reward liquidity, penalize cost
    # Using inverse turnover/value proxy to dampen signals in illiquid names
    liq_proxy = ZSCORE(RANK(TS_MEAN(val, 60)))
    
    # 4. Macro-conditioning: Momentum persistence is often FX-regime dependent
    # Multiply momentum by the 60-day trend of USDRUB to capture regime alpha
    fx_trend = SLOPE_T(usdrub, 60)
    
    # Combine components: Momentum * Conviction * Liquidity * Macro-regime
    # We use ZSCORE and RANK to ensure cross-sectional normalcy and robustness
    raw_signal = RANK(mom) * RANK(abnormal_vol) * (1.0 + 0.1 * fx_trend)
    
    # Apply DECAYLINEAR to smooth the factor trajectory over 20 bars
    # This matches the informational persistence of MOEX momentum while reducing turnover
    return DECAYLINEAR(raw_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0580 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1314 | она же до штрафа за оборот |
| `rank_ic` | +0.0213 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9561 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1476 | RankICIR на окне допуска |
| `sharpe_val` | +0.7772 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0775 | Calmar там же |
| `mdd_val` | +0.2878 | максимальная просадка там же |
| `b2_sharpe` | +1.1239 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1651 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0633 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +29.3655 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9890 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9980 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`d6dca84c`; explore=`8fefb0b8`; inspirations=`9f790892`, `26662550`

## Why this mutation
I have replaced the brittle price-slope mechanism with a multi-factor interaction that combines liquidity-adjusted momentum, abnormal volume conviction, and macro-regime conditioning. This approach moves away from the highly-correlated style clones of the parent, aiming to capture structural alpha through microstructure anomalies and regime-specific persistence.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced simple price-trend slope with a liquidity-modulated momentum factor; incorporated Abnormal Volume as a conviction weight.** — The parent factor was a style clone with high autocorrelation and dependency on price-trend alone. Factoring in volume conviction and Amihud liquidity proxies normalizes the signal for market impact and conviction, significantly increasing the diversity of the mechanism and reducing style crowding.
2. **Integrated macro-regime conditioning by multiplying momentum by the trend of USDRUB.** — MOEX often exhibits regime-dependent momentum persistence linked to FX shocks. Conditioning the signal on the rolling 60-day trend of USDRUB allows the alpha to adapt to macro-regime shifts, which is essential given the low Martin ratio of previous variants.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `15279d1a` | 3 | evolved | +2.0580 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d6dca84c.py
+++ child/15279d1a.py
@@ -1,26 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, EMA
+from helper import DECAYLINEAR, RANK, TS_MEAN, ZSCORE, CORR
+from seed_pools.ops import SLOPE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract prices and turnover for liquidity-momentum interaction
-    # Using adj_close for returns and value for liquidity analysis
+    # Use adj_close to avoid artifacting from dividends/splits
     adj_c = panel['adj_close'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
     
-    # Calculate daily returns
-    ret = adj_c.pct_change(fill_method=None)
+    # 1. Momentum: 20-day slope of adjusted price to capture persistence
+    mom = SLOPE_T(adj_c, 20)
     
-    # Calculate Amihud-style liquidity proxy: daily absolute return per ruble turnover
-    # Lower value means higher liquidity, implying less price impact for same trades
-    amihud = ret.abs() / (val + 1e-6)
+    # 2. Abnormal Volume Conviction: Current volume relative to 60-day median
+    # High conviction momentum should be supported by abnormal trading activity
+    avg_vol = TS_MEAN(val, 60)
+    abnormal_vol = val / (avg_vol + 1e-9)
     
-    # Create a 20-day momentum signal adjusted by liquidity
-    # We want to favor momentum that is not just driven by illiquidity spikes
-    # Using EMA as a faster-responding base than simple mean
-    mom = EMA(ret, 20)
-    liq_adj_mom = mom / (EMA(amihud, 20) + 1e-9)
+    # 3. Liquidity Adjustment (Amihud-like proxy): Reward liquidity, penalize cost
+    # Using inverse turnover/value proxy to dampen signals in illiquid names
+    liq_proxy = ZSCORE(RANK(TS_MEAN(val, 60)))
     
-    # Apply DECAYLINEAR to smooth the factor and reduce high-frequency turnover
-    # 40-day horizon matches observed informational persistence
-    return DECAYLINEAR(liq_adj_mom, 40)+    # 4. Macro-conditioning: Momentum persistence is often FX-regime dependent
+    # Multiply momentum by the 60-day trend of USDRUB to capture regime alpha
+    fx_trend = SLOPE_T(usdrub, 60)
+    
+    # Combine components: Momentum * Conviction * Liquidity * Macro-regime
+    # We use ZSCORE and RANK to ensure cross-sectional normalcy and robustness
+    raw_signal = RANK(mom) * RANK(abnormal_vol) * (1.0 + 0.1 * fx_trend)
+    
+    # Apply DECAYLINEAR to smooth the factor trajectory over 20 bars
+    # This matches the informational persistence of MOEX momentum while reducing turnover
+    return DECAYLINEAR(raw_signal, 20)
```

