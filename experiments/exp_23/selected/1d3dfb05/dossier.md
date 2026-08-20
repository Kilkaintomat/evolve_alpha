# Фактор `1d3dfb05` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary signals for directional count
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate directional count components with short-term reversal characteristics
    # We look for consistency in price movement over a 30-bar window
    up = (c > SHIFT(c, 1)).astype(float)
    dn = (c < SHIFT(c, 1)).astype(float)
    raw_signal = up - dn
    
    # Weight signal by relative volume to emphasize high-conviction moves
    # This shifts the focus toward microstructure-backed price trends
    vol_weight = RANK(v)
    weighted_signal = raw_signal * vol_weight
    
    # Apply linear decay to prioritize recent data over distant history
    # This addresses the 40-bar decay horizon issue observed in the parent
    decayed_signal = DECAYLINEAR(weighted_signal, 30)
    
    # Volatility normalization: divide by trailing 20-bar return standard deviation
    # This dampens signals in noisy, high-volatility regimes where RankIC tends to collapse
    vol_scale = TS_STD(ret, 20)
    final_factor = decayed_signal / (vol_scale + 1e-9)
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3782 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5580 | она же до штрафа за оборот |
| `rank_ic` | +0.0165 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8719 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0052 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2737 | RankICIR на окне допуска |
| `sharpe_val` | +1.3378 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5052 | Calmar там же |
| `mdd_val` | +0.3153 | максимальная просадка там же |
| `b2_sharpe` | +2.4797 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3305 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0195 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.9085 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9269 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9969 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7d7e9a87`; explore=`85385215`; inspirations=`d1e10707`, `a56fcc4b`

## Why this mutation
This model blends the high-persistence directional count mechanism from Parent 1 with microstructure features (overnight gaps and volume-price interplay) to enhance responsiveness and reduce style correlation. By applying a DECAYLINEAR smoothing filter and a volatility-dampening term, we mitigate the high MDD and low recency performance while keeping the turnover regularizer under control.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- The signal decay horizon is 40 bars, suggesting redundant information in the 60-day window. Reduce the lookback window or introduce a decay factor (DECAYLINEAR) to improve recency weights.
- The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.

## Concrete changes from the parent
1. **Introduced a decay-weighted directional count combined with volatility normalization.** — Replacing a simple moving average with DECAYLINEAR improves the recency weight of the signal. Dividing by TS_STD provides a structural buffer against volatile regimes, directly addressing the observed high MDD.
2. **Incorporate volume and turnover into the signal strength.** — Integrating volume-based conviction weights helps the ranking favor price movements backed by capital flows rather than idiosyncratic noise, reducing the correlation with pure momentum styles.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1d3dfb05` | 2 | evolved | +1.3782 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7d7e9a87.py
+++ child/1d3dfb05.py
@@ -1,13 +1,31 @@
-"""Alpha158 CNTD60: up-day share minus down-day share over 60 bars. qlib Alpha158DL.get_feature_config() feature; net directional count. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+from helper import TS_MEAN, SHIFT, TS_STD, DECAYLINEAR, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # дни роста
-    dn = (c < SHIFT(c, 1)).astype(float)  # дни падения
-    return TS_MEAN(up, 60) - TS_MEAN(dn, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract primary signals for directional count
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    
+    # Calculate directional count components with short-term reversal characteristics
+    # We look for consistency in price movement over a 30-bar window
+    up = (c > SHIFT(c, 1)).astype(float)
+    dn = (c < SHIFT(c, 1)).astype(float)
+    raw_signal = up - dn
+    
+    # Weight signal by relative volume to emphasize high-conviction moves
+    # This shifts the focus toward microstructure-backed price trends
+    vol_weight = RANK(v)
+    weighted_signal = raw_signal * vol_weight
+    
+    # Apply linear decay to prioritize recent data over distant history
+    # This addresses the 40-bar decay horizon issue observed in the parent
+    decayed_signal = DECAYLINEAR(weighted_signal, 30)
+    
+    # Volatility normalization: divide by trailing 20-bar return standard deviation
+    # This dampens signals in noisy, high-volatility regimes where RankIC tends to collapse
+    vol_scale = TS_STD(ret, 20)
+    final_factor = decayed_signal / (vol_scale + 1e-9)
+    
+    return final_factor
```

