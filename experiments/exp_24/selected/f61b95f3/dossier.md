# Фактор `f61b95f3` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Beta-neutralization: Remove market beta to focus on idiosyncratic residual return
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Institutional flow pressure: Close-to-VWAP divergence
    div = (c - v) / v
    
    # 3. Overnight Gap: Incorporate gap behavior as a distinct signal
    gap = (o - c.shift(1)) / c.shift(1)
    
    # 4. Adaptive scaling: Volatility-adjusted range using EMA
    range_vol = EMA((h - l) / c, 20)
    
    # 5. Combined Mechanism: Multi-factor signal combining residual return, flow divergence, and gap
    # We use longer DECAYLINEAR to lower turnover and meet the autocorrelation target >= 0.9
    raw_factor = (div + gap) / (range_vol + 1e-9) + res_ret
    smoothed_factor = DECAYLINEAR(raw_factor, 45)
    
    # Return the ranked cross-sectional factor
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0446 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1768 | она же до штрафа за оборот |
| `rank_ic` | +0.0182 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0620 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0013 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2775 | RankICIR на окне допуска |
| `sharpe_val` | +1.3847 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8681 | Calmar там же |
| `mdd_val` | +0.2559 | максимальная просадка там же |
| `b2_sharpe` | +3.0245 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5366 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0823 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +52.8614 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9566 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9878 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`2313b27b`; explore=`ccf2ccdc`; inspirations=`62849368`, `d74daba3`

## Why this mutation
I am introducing a beta-neutrality filter to align the signal with the fitness metric and using a longer decay window to address the turnover penalty identified by the lineage. The inclusion of an intraday gap term captures volatility regimes not currently represented, diversifying the mechanism beyond simple VWAP divergence.

## Insights used
- strategy_mutation
- strategy_mutation
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a beta-neutralization step to project the return signal onto the orthogonal complement of the market return.** — Aligns the factor with the beta-residual performance metric, which is the core target for the fitness function.
2. **Expanded the smoothing window from 10-bar DECAYLINEAR to 45-bar DECAYLINEAR and incorporated an overnight return component.** — Addresses the high turnover penalty observed in the parent and utilizes the overnight gap as a distinct, low-correlation signal source.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f61b95f3` | 4 | evolved | +2.0446 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `2313b27b` | 2 | evolved | +2.1194 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/2313b27b.py
+++ child/f61b95f3.py
@@ -1,23 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, TS_MEAN
-from seed_pools.ops import SMA_CN
+from helper import RANK, TS_MEAN, EMA, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract raw data into wide format
+    # Extract panel components
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    # Normalize volume by 60-day median to account for market liquidity shocks
-    v_norm = v / v.rolling(60).median()
-    # Relative intraday price placement as a mean reversion proxy
-    price_range = (h - l)
-    rel_pos = (c - l) / (price_range.replace(0, 1e-9))
-    # Signal: (volatility-adjusted) range-based divergence normalized for liquidity
-    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * price_range / v_norm
-    # Apply volatility scaling over 20 days to improve drawdown management
-    vol = TS_STD(panel['ret'].unstack('secid'), 20)
-    scaled_signal = raw_signal / (vol + 1e-9)
-    # Increase smoothing window to 30 to reduce signal turnover (target autocorr >= 0.9)
-    return SMA_CN(scaled_signal * rel_pos, 30, 2)+    o = panel['open'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # 1. Beta-neutralization: Remove market beta to focus on idiosyncratic residual return
+    beta = REGBETA(ret, mkt_ret, 252)
+    res_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 2. Institutional flow pressure: Close-to-VWAP divergence
+    div = (c - v) / v
+    
+    # 3. Overnight Gap: Incorporate gap behavior as a distinct signal
+    gap = (o - c.shift(1)) / c.shift(1)
+    
+    # 4. Adaptive scaling: Volatility-adjusted range using EMA
+    range_vol = EMA((h - l) / c, 20)
+    
+    # 5. Combined Mechanism: Multi-factor signal combining residual return, flow divergence, and gap
+    # We use longer DECAYLINEAR to lower turnover and meet the autocorrelation target >= 0.9
+    raw_factor = (div + gap) / (range_vol + 1e-9) + res_ret
+    smoothed_factor = DECAYLINEAR(raw_factor, 45)
+    
+    # Return the ranked cross-sectional factor
+    return RANK(smoothed_factor)
```

