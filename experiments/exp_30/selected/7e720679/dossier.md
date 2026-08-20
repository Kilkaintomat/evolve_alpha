# Фактор `7e720679` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # extract prices for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # overnight gap: reversal of overnight move (close to open)
    # shift(1) is used to capture the previous day close
    gap = (c.shift(1) - o) / c.shift(1)
    
    # intraday reversal: vwap to close ratio
    # measures intraday pressure; high vwap vs close suggests selling pressure
    intraday = (v - c) / c
    
    # combine components: integrate gap reversal and intraday pressure
    # use ZSCORE to ensure components are on comparable scales
    signal = ZSCORE(gap) + ZSCORE(intraday)
    
    # smooth signal with EMA to lower turnover (autocorr improvement)
    # 10-bar window provides stable signal persistence
    smoothed_signal = EMA(signal, 10)
    
    # final cross-sectional rank for long-only book
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.7258 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9930 | она же до штрафа за оборот |
| `rank_ic` | +0.0099 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.3071 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0919 | RankICIR на окне допуска |
| `sharpe_val` | +1.0292 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6938 | Calmar там же |
| `mdd_val` | +0.3357 | максимальная просадка там же |
| `b2_sharpe` | -2.8955 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5948 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0462 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +1087.5 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8229 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`f409f5c4`; explore=`0e908435`; inspirations=`82579af3`, `769bd7b3`

## Why this mutation
This model addresses the excessive turnover and lack of nuance in previous strategies by moving from binary comparisons to a continuous, liquidity-adjusted VWAP-to-Close reversal mechanism. By smoothing the signal with an EMA and incorporating an overnight gap component, it creates a robust, low-churn factor that aligns with the market-residual forward return.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover (1942) is excessively high... Introduce DECAYLINEAR or EMA to smooth the factor
- [mechanism_shift][beneficial][high]: Replace with a price-volume interplay mechanism like VWAP-to-Close ratio...
- [new_mechanism][beneficial][high]: Incorporate overnight gap information (close_prev to open_curr)...

## Concrete changes from the parent
1. **Replaced binary boolean factor with a continuous VWAP-to-Close reversal signal smoothed by an EMA.** — Binary factors create high turnover due to threshold flipping; a continuous ZSCORE-normalized signal provides a gradient that stabilizes the rank-ordering and reduces transaction costs.
2. **Incorporated an overnight gap component (Open/Close ratio) to capture mean-reversion signals.** — Daily opening gaps provide significant information about overnight sentiment that intraday metrics ignore; combining this with the VWAP reversal improves the capture of persistent alpha.
3. **Applied an EMA smoothing layer to the composite factor.** — High autocorrelation is critical for keeping turnover low in long-only books; EMA smoothing enforces consistency across daily bars, reducing the turnover regularizer penalty.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7e720679` | 2 | evolved | -1.7258 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f409f5c4` | 1 | seed | -0.2287 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f409f5c4.py
+++ child/7e720679.py
@@ -1,11 +1,28 @@
-"""Alpha158 MA5: simple moving average of close over 5 bars, over the latest close. qlib Alpha158DL.get_feature_config() feature; trend level with the price unit removed. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN
-
+from helper import ZSCORE, EMA, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    return TS_MEAN(c, 5) / c  # итоговый признак Alpha158 (wide begin x secid)+    # extract prices for signal construction
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    
+    # overnight gap: reversal of overnight move (close to open)
+    # shift(1) is used to capture the previous day close
+    gap = (c.shift(1) - o) / c.shift(1)
+    
+    # intraday reversal: vwap to close ratio
+    # measures intraday pressure; high vwap vs close suggests selling pressure
+    intraday = (v - c) / c
+    
+    # combine components: integrate gap reversal and intraday pressure
+    # use ZSCORE to ensure components are on comparable scales
+    signal = ZSCORE(gap) + ZSCORE(intraday)
+    
+    # smooth signal with EMA to lower turnover (autocorr improvement)
+    # 10-bar window provides stable signal persistence
+    smoothed_signal = EMA(signal, 10)
+    
+    # final cross-sectional rank for long-only book
+    return RANK(smoothed_signal)
```

