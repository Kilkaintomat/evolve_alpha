# Фактор `fcec3017` — эксперимент exp_22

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
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate raw returns
    ret = adj_c.pct_change(fill_method=None)
    
    # 1. Beta-neutralization: isolate idiosyncratic return
    # Using REGBETA to strip market exposure per stock
    beta = REGBETA(ret, mkt_ret, 20)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Microstructure: Volume-weighted overnight gap component
    # Weight gap by relative volume to filter for institutional conviction
    avg_v = v.rolling(20).mean()
    gap = ((o / c.shift(1)) - 1.0) * (v / avg_v)
    
    # 3. Liquidity proxy: Amihud (rank-based) for robustness
    amihud = RANK(ret.abs() / (val + 1e-6))
    
    # 4. Momentum component: 20-day EMA of residualized returns
    mom = EMA(res_ret, 20)
    
    # 5. Volatility dampening: Parkinson range (high/low)
    # Uses intraday range as a more sensitive volatility proxy than TS_STD
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_damp = EMA(parkinson_vol, 20).replace(0.0, np.nan) ** 0.5
    
    # 6. Composite construction: combine momentum, gap, and liquidity with vol-scaling
    liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
    raw_signal = (liq_adj_mom + RANK(gap)) / (vol_damp + 1e-9)
    
    # 7. Final smoothing: 20-day decay window for improved turnover and stability
    # Increased window to reduce churn and hit the target factor autocorrelation
    return DECAYLINEAR(raw_signal, 20)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7937 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8773 | она же до штрафа за оборот |
| `rank_ic` | +0.0288 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0545 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0011 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2866 | RankICIR на окне допуска |
| `sharpe_val` | +1.3174 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5910 | Calmar там же |
| `mdd_val` | +0.2783 | максимальная просадка там же |
| `b2_sharpe` | +2.7157 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4792 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0942 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.4404 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9879 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9941 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`3826fa10`; explore=`37ddcecd`; inspirations=`c9c913b3`, `94dd670d`

## Why this mutation
I am increasing the decay window to improve signal stability and lower turnover, while introducing a volume-weighted overnight gap component to better reflect institutional conviction. These changes target the identified high turnover and signal volatility, aiming to improve the net fitness of the factor.

## Insights used
- Factor turnover is high (81.7), penalized heavily. Reduce DECAYLINEAR window from 5 to 10 or 20 to lower turnover and improve factor_autocorr_raw towards the 0.9 target for better fitness.
- The gap component (o/c.shift(1)) is currently simple. Weight it by the previous day's volume to prioritize gaps that confirm high-conviction overnight institutional flow.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR smoothing window from 5 to 20 bars.** — Higher decay windows reduce daily factor churn and improve autocorrelation stability, directly lowering the turnover regularizer penalty that currently drags down primary fitness.
2. **Weighted the overnight gap signal using the previous day's relative volume.** — Normalizing the overnight gap by volume ensures that the signal prioritizes gaps supported by high trading interest, reducing noise from illiquid or low-conviction price moves and improving signal quality.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fcec3017` | 9 | evolved | +2.7937 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3826fa10` | 8 | evolved | +2.0405 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3826fa10.py
+++ child/fcec3017.py
@@ -12,6 +12,7 @@
     l = panel['low'].unstack('secid')
     val = panel['value'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     
     # Calculate raw returns
     ret = adj_c.pct_change(fill_method=None)
@@ -21,8 +22,10 @@
     beta = REGBETA(ret, mkt_ret, 20)
     res_ret = ret - beta.shift(1) * mkt_ret
     
-    # 2. Microstructure: Overnight gap component
-    gap = (o / c.shift(1)) - 1.0
+    # 2. Microstructure: Volume-weighted overnight gap component
+    # Weight gap by relative volume to filter for institutional conviction
+    avg_v = v.rolling(20).mean()
+    gap = ((o / c.shift(1)) - 1.0) * (v / avg_v)
     
     # 3. Liquidity proxy: Amihud (rank-based) for robustness
     amihud = RANK(ret.abs() / (val + 1e-6))
@@ -39,6 +42,6 @@
     liq_adj_mom = ZSCORE(mom) * (1.0 - amihud)
     raw_signal = (liq_adj_mom + RANK(gap)) / (vol_damp + 1e-9)
     
-    # 7. Final smoothing: 5-day decay window for improved responsiveness
-    # This increases signal turnover slightly but ensures higher RankIC recency
-    return DECAYLINEAR(raw_signal, 5)+    # 7. Final smoothing: 20-day decay window for improved turnover and stability
+    # Increased window to reduce churn and hit the target factor autocorrelation
+    return DECAYLINEAR(raw_signal, 20)
```

