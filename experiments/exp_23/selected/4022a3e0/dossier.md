# Фактор `4022a3e0` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure signal: Price deviation from VWAP
    # Captures intraday execution pressure imbalances
    price_vwap_dev = (c / vwap) - 1.0
    
    # 2. Smooth the signal to reduce churn and increase stability
    # Extended window to 60 days to capture persistent inefficiencies
    smoothed_dev = DECAYLINEAR(price_vwap_dev, 60)
    
    # 3. Beta-residualization to isolate idiosyncratic alpha
    # Removing systematic risk exposure improves long-short book performance
    beta = REGBETA(ret, mkt, 252)
    residual_alpha = smoothed_dev - (beta.shift(1) * mkt)
    
    # 4. Cross-sectional ranking
    # Ensures distribution stability across the 50-stock universe
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9155 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4318 | она же до штрафа за оборот |
| `rank_ic` | +0.0166 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.1934 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1754 | RankICIR на окне допуска |
| `sharpe_val` | +0.5040 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7171 | Calmar там же |
| `mdd_val` | +0.3418 | максимальная просадка там же |
| `b2_sharpe` | +0.0892 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0081 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0590 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +206.5195 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5277 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`20481350`; explore=`b441db50`; inspirations=`692152ee`, `291a864e`

## Why this mutation
This mutation preserves the price-VWAP microstructure inefficiency signal while drastically reducing turnover by substituting the volatile EMA(5) with a 60-day DECAYLINEAR smoothing. It also adds a beta-residualization step using REGBETA to strip systematic risk and enhance the B2 net PnL, directly addressing the turnover and performance gaps identified in the lineage.

## Insights used
- turnover_reduction
- mechanism_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Replaced the short-term EMA(5) smoothing with a 60-day DECAYLINEAR filter to enforce signal persistence and reduce turnover.** — High churn (turnover 168.0) was a major fitness penalty; extending the lookback period and using a decay-linear weighted average stabilizes the rank-ordering significantly.
2. **Integrated explicit beta-residualization using REGBETA(..., 252) against the market return.** — The previous benchmark-relative term was non-linear and unstable; residualizing against market beta ensures the factor captures idiosyncratic price-volume flow, improving B2 net PnL.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4022a3e0` | 3 | evolved | +0.9155 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/20481350.py
+++ child/4022a3e0.py
@@ -1,19 +1,27 @@
-"""Alpha#15 (Kakushadze 2016): (-1 * sum(rank(correlation(rank(high), rank(volume), 3)), 3)).
-
-Data: high, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_SUM
-
+from helper import DECAYLINEAR, RANK, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    rh = RANK(h)  # ранг максимума
-    rv = RANK(v)  # ранг объёма
-    corr3 = rh.rolling(3, min_periods=3).corr(rv, pairwise=False)  # 3-дн. корр. (окно<5, инлайн)
-    return -1.0 * TS_SUM(RANK(corr3), 3)  # минус 3-дн. сумма рангов корреляции high и объёма+    # Core price and volume data extraction
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure signal: Price deviation from VWAP
+    # Captures intraday execution pressure imbalances
+    price_vwap_dev = (c / vwap) - 1.0
+    
+    # 2. Smooth the signal to reduce churn and increase stability
+    # Extended window to 60 days to capture persistent inefficiencies
+    smoothed_dev = DECAYLINEAR(price_vwap_dev, 60)
+    
+    # 3. Beta-residualization to isolate idiosyncratic alpha
+    # Removing systematic risk exposure improves long-short book performance
+    beta = REGBETA(ret, mkt, 252)
+    residual_alpha = smoothed_dev - (beta.shift(1) * mkt)
+    
+    # 4. Cross-sectional ranking
+    # Ensures distribution stability across the 50-stock universe
+    return RANK(residual_alpha)
```

