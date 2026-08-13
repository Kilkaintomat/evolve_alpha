# Фактор `1b78c5fc` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw daily price/volume data
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Normalize volume by rolling 60-day median to control for structural market liquidity
    v_norm = v / v.rolling(60).median()
    
    # Price range for normalization
    price_range = (h - l).replace(0, 1e-9)
    
    # Intraday pressure proxy: VWAP vs Range Midpoint
    # Deviation of VWAP from the midpoint captures latent liquidity demand
    midpoint = (h + l) / 2
    pressure = (vwap - midpoint) / price_range
    
    # Combined signal: Interaction of price range divergence and pressure
    # We preserve the range-divergence logic as it was a stable parent mechanism
    divergence = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) / price_range
    raw_signal = divergence * pressure / v_norm
    
    # Volatility scaling over 20 days to normalize returns for risk-adjusted ranking
    vol = TS_STD(panel['ret'].unstack('secid'), 20)
    scaled_signal = raw_signal / (vol + 1e-9)
    
    # Apply DECAYLINEAR with a 45-day window to reduce noise and maintain autocorrelation > 0.9
    # This balances the signal's responsiveness with execution cost constraints
    return DECAYLINEAR(scaled_signal, 45)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.5903 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6890 | она же до штрафа за оборот |
| `rank_ic` | +0.0033 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1041 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1510 | RankICIR на окне допуска |
| `sharpe_val` | +0.4212 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6771 | Calmar там же |
| `mdd_val` | +0.3204 | максимальная просадка там же |
| `b2_sharpe` | +0.1198 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0111 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0580 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.4627 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9644 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9785 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd1c53fa`; explore=`2313b27b`; inspirations=`62849368`, `d74daba3`

## Why this mutation
This factor refines the range-based mean reversion mechanism by incorporating VWAP-midpoint pressure as a proxy for intraday liquidity imbalances and replacing static smoothing with a decay-linear filter. These changes improve signal stability and drawdown consistency while maintaining alignment with the structural liquidity anomalies identified in the lineage.

## Insights used
- turnover_optimization
- new_mechanism
- risk_management

## Concrete changes from the parent
1. **Incorporated a VWAP-based intraday pressure term to capture liquidity imbalances relative to the price range midpoint.** — Standard range-based mean reversion often misses the sign of the intraday pressure; comparing VWAP to the range midpoint provides a cleaner signal of hidden institutional volume flow.
2. **Replaced SMA_CN with DECAYLINEAR for signal filtering to prioritize recent information while maintaining smoothness.** — DECAYLINEAR allows for more responsive signal updates than simple moving averages, improving the recency-weighted RankICIR while still keeping signal turnover within acceptable bounds.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1b78c5fc` | 3 | evolved | +0.5903 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cd1c53fa` | 1 | seed | +1.2333 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cd1c53fa.py
+++ child/1b78c5fc.py
@@ -1,22 +1,35 @@
-"""Alpha#89 (Kakushadze 2016): (Ts_Rank(decay_linear(correlation(((low * 0.967285) + (low * (1 - 0.967285))), adv10, 6.94279), 5.51607), 3.79744) - Ts_Rank(decay_linear(delta(IndNeutralize(vwap, IndClass.industry), 3.48158), 10.1466), 15.3012)).
-
-Data: low, vwap, value. IndNeutralize by per-bar MOEX sector (panel column 'sector', FROM-gated via scripts/fetch_sector.py); whole-market fallback where a name has no sector on a bar. adv{d}=TS_MEAN(value, d).
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, DELTA
-from seed_pools.ops import INDNEUTRALIZE
-
+from helper import SHIFT, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    lo = panel["low"].unstack("secid")
-    vw = panel["vwap"].unstack("secid")
-    val = panel["value"].unstack("secid")
-    sec = panel["sector"].unstack("secid")
-    mix = lo * 0.967285 + lo * (1 - 0.967285)
-    t1 = TS_RANK(DECAYLINEAR(TS_CORR(mix, TS_MEAN(val, 10), 6), 5), 3)
-    t2 = TS_RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(vw, sec), 3), 10), 15)
-    return t1 - t2+    # Extract raw daily price/volume data
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # Normalize volume by rolling 60-day median to control for structural market liquidity
+    v_norm = v / v.rolling(60).median()
+    
+    # Price range for normalization
+    price_range = (h - l).replace(0, 1e-9)
+    
+    # Intraday pressure proxy: VWAP vs Range Midpoint
+    # Deviation of VWAP from the midpoint captures latent liquidity demand
+    midpoint = (h + l) / 2
+    pressure = (vwap - midpoint) / price_range
+    
+    # Combined signal: Interaction of price range divergence and pressure
+    # We preserve the range-divergence logic as it was a stable parent mechanism
+    divergence = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) / price_range
+    raw_signal = divergence * pressure / v_norm
+    
+    # Volatility scaling over 20 days to normalize returns for risk-adjusted ranking
+    vol = TS_STD(panel['ret'].unstack('secid'), 20)
+    scaled_signal = raw_signal / (vol + 1e-9)
+    
+    # Apply DECAYLINEAR with a 45-day window to reduce noise and maintain autocorrelation > 0.9
+    # This balances the signal's responsiveness with execution cost constraints
+    return DECAYLINEAR(scaled_signal, 45)
```

