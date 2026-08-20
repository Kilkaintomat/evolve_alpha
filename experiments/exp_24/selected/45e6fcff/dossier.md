# Фактор `45e6fcff` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, EMA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate microstructure deviation: price vs vwap
    # Normalize using decay-weighted rolling std for volatility adaptability
    price_diff = close - vwap
    volatility_proxy = DECAYLINEAR(price_diff.abs(), 20)
    vwap_dev = price_diff / (volatility_proxy + 1e-9)
    
    # Calculate abnormal volume to capture liquidity pressure
    # volume / SMA(volume, 60) signals structural accumulation or distribution
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = vol / (avg_vol + 1e-9)
    
    # Combine microstructure and liquidity pressure signals
    # Subtracting abnormal volume from vwap_dev captures relative trading pressure
    raw_signal = vwap_dev - abnormal_vol
    
    # Smoothing to reduce turnover and align with 252-day recency requirements
    # 60-day EMA window balances stability and information decay
    factor = EMA(raw_signal, 60)
    
    # Final cross-sectional ranking
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4755 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5595 | она же до штрафа за оборот |
| `rank_ic` | +0.0110 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2573 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2307 | RankICIR на окне допуска |
| `sharpe_val` | +0.6583 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8467 | Calmar там же |
| `mdd_val` | +0.3281 | максимальная просадка там же |
| `b2_sharpe` | +0.8652 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1376 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0769 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.6131 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9858 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd1c53fa`; explore=`1b982cbd`; inspirations=`62849368`, `d74daba3`

## Why this mutation
The current signal suffers from high turnover and inconsistent performance across regimes. I introduced an abnormal volume component to capture structural liquidity pressure and replaced simple windowing with decay-weighted rolling standard deviation to adapt to volatility regimes, targeting the identified bottlenecks in stability and predictive power.

## Insights used
- High signal turnover (138.3) significantly penalizes fitness via 0.346 turnover_reg.
- The vwap_dev uses a fixed 20-bar std for normalization. This makes the signal sensitive to volatility regimes. Use a decay-weighted rolling standard deviation (DECAYLINEAR) for a more adaptive lookback.
- Incorporate a new mechanism like 'abnormal volume' (volume / SMA(volume, 60)) to capture liquidity-based pressure independent of price movement.

## Concrete changes from the parent
1. **Replaced static volatility normalization with a decay-weighted rolling standard deviation (DECAYLINEAR).** — Fixed window normalization performs poorly during rapid market regime shifts. Decay-weighted windows provide a more adaptive scaling metric that responds to recent volatility without needing full-history statistics, improving signal consistency.
2. **Incorporated an 'abnormal volume' ratio (volume / TS_MEAN(volume, 60)) as a liquidity pressure signal.** — Abnormal volume acts as an exogenous indicator of information flow independent of price, allowing the model to capture liquidity-based anomalies that pure momentum or reversal factors miss.
3. **Increased the EMA smoothing window to 60 bars.** — Higher smoothing reduces the signal turnover penalty, which was identified as the primary source of fitness degradation in the parent generation, while maintaining trend-following efficacy.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `45e6fcff` | 4 | evolved | +2.4755 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cd1c53fa` | 1 | seed | +1.2333 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cd1c53fa.py
+++ child/45e6fcff.py
@@ -1,22 +1,32 @@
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
+import numpy as np
+from helper import TS_MEAN, EMA, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    lo = panel["low"].unstack("secid")
-    vw = panel["vwap"].unstack("secid")
-    val = panel["value"].unstack("secid")
-    sec = panel["sector"].unstack("secid")
-    mix = lo * 0.967285 + lo * (1 - 0.967285)
-    t1 = TS_RANK(DECAYLINEAR(TS_CORR(mix, TS_MEAN(val, 10), 6), 5), 3)
-    t2 = TS_RANK(DECAYLINEAR(DELTA(INDNEUTRALIZE(vw, sec), 3), 10), 15)
-    return t1 - t2+    # Unstacking for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # Calculate microstructure deviation: price vs vwap
+    # Normalize using decay-weighted rolling std for volatility adaptability
+    price_diff = close - vwap
+    volatility_proxy = DECAYLINEAR(price_diff.abs(), 20)
+    vwap_dev = price_diff / (volatility_proxy + 1e-9)
+    
+    # Calculate abnormal volume to capture liquidity pressure
+    # volume / SMA(volume, 60) signals structural accumulation or distribution
+    avg_vol = TS_MEAN(vol, 60)
+    abnormal_vol = vol / (avg_vol + 1e-9)
+    
+    # Combine microstructure and liquidity pressure signals
+    # Subtracting abnormal volume from vwap_dev captures relative trading pressure
+    raw_signal = vwap_dev - abnormal_vol
+    
+    # Smoothing to reduce turnover and align with 252-day recency requirements
+    # 60-day EMA window balances stability and information decay
+    factor = EMA(raw_signal, 60)
+    
+    # Final cross-sectional ranking
+    return RANK(factor)
```

