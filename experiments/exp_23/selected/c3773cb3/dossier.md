# Фактор `c3773cb3` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required fields: adjusted close and vwap for divergence analysis
    adj_c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate divergence of price from VWAP. Positive means price is above VWAP (relative strength)
    divergence = (adj_c - vwap) / adj_c

    # Use a 30-day exponential decay window instead of 60-day mean to capture more recent price action
    # This reduces signal lag and improves the decay horizon.
    decayed_divergence = DECAYLINEAR(divergence, 30)

    # Calculate volatility of returns over 20 bars to scale the signal
    # This prevents the factor from taking large positions during high volatility regimes
    ret = panel['ret'].unstack('secid')
    vol = TS_STD(ret, 20)

    # Normalize the divergence by volatility to dampen noisy signals
    # We add a small epsilon to avoid division by zero
    signal = decayed_divergence / (vol + 1e-6)

    # Return the wide signal matrix
    return signal
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9758 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.0159 | она же до штрафа за оборот |
| `rank_ic` | +0.0217 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8768 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2490 | RankICIR на окне допуска |
| `sharpe_val` | +0.4189 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7086 | Calmar там же |
| `mdd_val` | +0.2989 | максимальная просадка там же |
| `b2_sharpe` | +0.1315 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0154 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0856 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.0687 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9942 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9919 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7d7e9a87`; explore=`71884152`; inspirations=`d1e10707`, `bf6ef393`

## Why this mutation
This model blends the directional momentum logic of Parent 1 with microstructure information (VWAP/Close divergence) and volatility scaling to improve responsiveness. I replaced the fixed 60-day directional count with a decay-weighted VWAP-vs-Close divergence, scaled by trailing volatility, to dampen signals in noisy regimes.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- Shift from pure price/volume rank-correlations to volume-price divergence signals, such as VWAP versus close price.

## Concrete changes from the parent
1. **Replaced the uniform directional trend count with a volatility-scaled divergence between close price and VWAP.** — Using VWAP-Close divergence introduces microstructure information that captures overextension better than simple directional movement alone. Scaling by volatility (TS_STD) helps mitigate the signal's impact during high-volatility periods, directly addressing the high MDD observed in the parent.
2. **Applied an exponential decay weight to the historical return divergence.** — Replacing the simple 60-bar TS_MEAN with DECAYLINEAR (halving the lookback window efficacy) provides more weight to recent information, improving the signal's decay horizon and reducing the reliance on stale trend data.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c3773cb3` | 2 | evolved | +1.9758 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7d7e9a87.py
+++ child/c3773cb3.py
@@ -1,13 +1,27 @@
-"""Alpha158 CNTD60: up-day share minus down-day share over 60 bars. qlib Alpha158DL.get_feature_config() feature; net directional count. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+from helper import TS_MEAN, TS_STD, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # дни роста
-    dn = (c < SHIFT(c, 1)).astype(float)  # дни падения
-    return TS_MEAN(up, 60) - TS_MEAN(dn, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract required fields: adjusted close and vwap for divergence analysis
+    adj_c = panel['adj_close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    
+    # Calculate divergence of price from VWAP. Positive means price is above VWAP (relative strength)
+    divergence = (adj_c - vwap) / adj_c
+
+    # Use a 30-day exponential decay window instead of 60-day mean to capture more recent price action
+    # This reduces signal lag and improves the decay horizon.
+    decayed_divergence = DECAYLINEAR(divergence, 30)
+
+    # Calculate volatility of returns over 20 bars to scale the signal
+    # This prevents the factor from taking large positions during high volatility regimes
+    ret = panel['ret'].unstack('secid')
+    vol = TS_STD(ret, 20)
+
+    # Normalize the divergence by volatility to dampen noisy signals
+    # We add a small epsilon to avoid division by zero
+    signal = decayed_divergence / (vol + 1e-6)
+
+    # Return the wide signal matrix
+    return signal
```

