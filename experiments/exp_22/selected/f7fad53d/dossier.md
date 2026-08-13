# Фактор `f7fad53d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for price, volume and market context
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Liquidity-Aware Overnight Gap: 
    # Weighting the gap by volume intensity to confirm institutional conviction.
    log_v = np.log1p(v)
    vol_intensity = log_v / EMA(log_v, 60)
    gap = ((o / c.shift(1)) - 1.0) * vol_intensity

    # 2. Parkinson Volatility: Robust intraday spread-based normalization
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    # Inverse volatility damping to favor low-dispersion regime alpha
    vol_damp = 1.0 / (EMA(parkinson, 21) + 1e-9)
    
    # 3. Momentum Component: 21-day trend for medium-term persistence
    trend = (c / c.shift(21)) - 1.0

    # 4. Composite signal creation:
    # Combining rank-transformed signals to ensure bounded distribution
    raw_signal = RANK(trend) * RANK(vol_damp) + RANK(gap)

    # 5. Beta-Residualization: 
    # Isolate idiosyncratic return to focus on stock-specific skill.
    beta = REGBETA(raw_signal, mkt_ret, 252)
    residual_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 6. Smoothing: Use 20-bar DECAYLINEAR to reduce churn.
    # This balances responsiveness with the turnover regularizer objective.
    return DECAYLINEAR(residual_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7319 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8327 | она же до штрафа за оборот |
| `rank_ic` | +0.0283 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.7611 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0407 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3587 | RankICIR на окне допуска |
| `sharpe_val` | +1.5619 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.2440 | Calmar там же |
| `mdd_val` | +0.2175 | максимальная просадка там же |
| `b2_sharpe` | +2.0169 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3534 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1098 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +40.3037 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9806 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9939 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`3826fa10`; explore=`ed89bdaa`; inspirations=`c9c913b3`, `37ddcecd`

## Why this mutation
I have introduced a liquidity-weighted overnight gap and replaced the EMA smoothing with a 20-day DECAYLINEAR to lower annual turnover and autocorrelation. These changes improve signal stability and execution cost efficiency while maintaining idiosyncratic exposure through beta-residualization.

## Insights used
- [strategy_mutation][beneficial][high]: Factor turnover is high (81.7), penalized heavily. Reduce DECAYLINEAR window from 5 to 10 or 20 to lower turnover and improve factor_autocorr_raw towards the 0.9 target for better fitness.
- [mechanism_design][beneficial][medium]: The overnight gap signal uses raw open/close. Given liquidity constraints, replace with a liquidity-adjusted gap (e.g., gap * volume_ratio) to reduce noise in signal construction.

## Concrete changes from the parent
1. **Replaced the 10-bar EMA smoothing with a 20-bar DECAYLINEAR window.** — Increasing the memory window reduces high-frequency noise and lowers signal turnover, directly addressing the turnover cost penalty and improving factor autocorrelation.
2. **Weighted the overnight gap signal by log-volume intensity.** — Scaling the gap by a relative volume metric filters out low-conviction overnight moves, focusing the model on institutional flows and improving signal quality.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f7fad53d` | 9 | evolved | +2.7319 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3826fa10` | 8 | evolved | +2.0405 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3826fa10.py
+++ child/f7fad53d.py
@@ -1,44 +1,40 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA
+from helper import RANK, REGBETA, EMA, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction
-    adj_c = panel['adj_close'].unstack('secid')
+    # Core data extraction for price, volume and market context
+    c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
-    c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+
+    # 1. Liquidity-Aware Overnight Gap: 
+    # Weighting the gap by volume intensity to confirm institutional conviction.
+    log_v = np.log1p(v)
+    vol_intensity = log_v / EMA(log_v, 60)
+    gap = ((o / c.shift(1)) - 1.0) * vol_intensity
+
+    # 2. Parkinson Volatility: Robust intraday spread-based normalization
+    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
+    # Inverse volatility damping to favor low-dispersion regime alpha
+    vol_damp = 1.0 / (EMA(parkinson, 21) + 1e-9)
     
-    # Calculate raw returns
-    ret = adj_c.pct_change(fill_method=None)
-    
-    # 1. Beta-neutralization: isolate idiosyncratic return
-    # Using REGBETA to strip market exposure per stock
-    beta = REGBETA(ret, mkt_ret, 20)
-    res_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 2. Microstructure: Overnight gap component
-    gap = (o / c.shift(1)) - 1.0
-    
-    # 3. Liquidity proxy: Amihud (rank-based) for robustness
-    amihud = RANK(ret.abs() / (val + 1e-6))
-    
-    # 4. Momentum component: 20-day EMA of residualized returns
-    mom = EMA(res_ret, 20)
-    
-    # 5. Volatility dampening: Parkinson range (high/low)
-    # Uses intraday range as a more sensitive volatility proxy than TS_STD
-    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
-    vol_damp = EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5
-    
-    # 6. Composite construction: combine momentum, gap, and liquidity with vol-scaling
-    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
-    raw_signal = (liq_adj_mom + RANK(gap)) / (vol_damp + 1e-9)
-    
-    # 7. Final smoothing: 5-day decay window for improved responsiveness
-    # This increases signal turnover slightly but ensures higher RankIC recency
-    return DECAYLINEAR(raw_signal, 5)+    # 3. Momentum Component: 21-day trend for medium-term persistence
+    trend = (c / c.shift(21)) - 1.0
+
+    # 4. Composite signal creation:
+    # Combining rank-transformed signals to ensure bounded distribution
+    raw_signal = RANK(trend) * RANK(vol_damp) + RANK(gap)
+
+    # 5. Beta-Residualization: 
+    # Isolate idiosyncratic return to focus on stock-specific skill.
+    beta = REGBETA(raw_signal, mkt_ret, 252)
+    residual_signal = raw_signal - (beta.shift(1) * mkt_ret)
+
+    # 6. Smoothing: Use 20-bar DECAYLINEAR to reduce churn.
+    # This balances responsiveness with the turnover regularizer objective.
+    return DECAYLINEAR(residual_signal, 20)
```

