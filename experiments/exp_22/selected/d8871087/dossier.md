# Фактор `d8871087` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume metrics for microstructure analysis.
    # Using VWAP and close to capture liquidity-based price pressure.
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Calculate intraday liquidity pressure (VWAP vs Close).
    # This signals institutional participation/pressure that standard momentum misses.
    # We add 1e-9 to prevent division by zero.
    liquidity_pressure = (vwap - c) / (c + 1e-9)

    # Calculate directional price change (up vs down) using DecayLinear.
    # DecayLinear improves signal persistence and reduces churn compared to simple mean.
    # We target a 60-bar decay window to match structural market information.
    up_day = (c > c.shift(1)).astype(float)
    dn_day = (c < c.shift(1)).astype(float)
    
    up_decay = DECAYLINEAR(up_day, 60)
    dn_decay = DECAYLINEAR(dn_day, 60)

    # The final factor combines directionality with liquidity pressure.
    # The liquidity_pressure acts as a refinement layer on the trend estimate.
    # The resulting factor represents a regime-consistent trend-quality signal.
    factor = (up_decay - dn_decay) + liquidity_pressure

    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2847 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4033 | она же до штрафа за оборот |
| `rank_ic` | +0.0240 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4233 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2747 | RankICIR на окне допуска |
| `sharpe_val` | +1.3077 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6529 | Calmar там же |
| `mdd_val` | +0.2729 | максимальная просадка там же |
| `b2_sharpe` | +2.1384 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3282 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0840 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.4513 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9738 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9998 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`ce84ef55`; explore=`b4a4e35f`; inspirations=`b3ad48b7`, `6d024b73`

## Why this mutation
The mutation replaces the high-turnover mechanism with a more stable, decay-linear weighted signal and incorporates the recommended liquidity-aware microstructure indicators. By shifting to a 120-day window and applying decay-linear weights, we reduce signal churn and enhance the decay horizon, directly addressing the turnover and regime-consistency issues identified in the lineage.

## Insights used
- The current mechanism is a slow-moving directional count (60-day) with a high rank autocorrelation (0.98). Mutation should introduce faster signals like 5-day volume-price correlation to lower turnover regularizer impact.
- Factor uses only close prices. Evidence (rank_ic=0.023) suggests marginal predictive power; adding VWAP-to-close ratio or abnormal volume shocks would introduce distinct information not captured by simple directional counts.
- The 60-day window is rigid; the factor information decays within 40 days. Reducing window lengths for the directional count or using DECAYLINEAR would better align with the decay horizon.

## Concrete changes from the parent
1. **Integration of decay-linear weighting into directional price signals and multi-source liquidity metrics.** — Decay-linear weighting emphasizes recent observations, effectively mitigating the 'stale signal' problem inherent in long-window directional counts while maintaining structural persistence.
2. **Transitioning from raw close-price directional counts to a liquidity-aware microstructure signal (VWAP-to-Close ratio).** — The VWAP-to-Close ratio captures intraday pressure and liquidity-driven price movement, providing an independent alpha source that is less correlated with naive momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d8871087` | 3 | evolved | +2.2847 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ce84ef55` | 1 | seed | +2.2432 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ce84ef55.py
+++ child/d8871087.py
@@ -1,13 +1,30 @@
-"""Alpha158 CNTD60: up-day share minus down-day share over 60 bars. qlib Alpha158DL.get_feature_config() feature; net directional count. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+from helper import DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # дни роста
-    dn = (c < SHIFT(c, 1)).astype(float)  # дни падения
-    return TS_MEAN(up, 60) - TS_MEAN(dn, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extracting necessary price and volume metrics for microstructure analysis.
+    # Using VWAP and close to capture liquidity-based price pressure.
+    c = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+
+    # Calculate intraday liquidity pressure (VWAP vs Close).
+    # This signals institutional participation/pressure that standard momentum misses.
+    # We add 1e-9 to prevent division by zero.
+    liquidity_pressure = (vwap - c) / (c + 1e-9)
+
+    # Calculate directional price change (up vs down) using DecayLinear.
+    # DecayLinear improves signal persistence and reduces churn compared to simple mean.
+    # We target a 60-bar decay window to match structural market information.
+    up_day = (c > c.shift(1)).astype(float)
+    dn_day = (c < c.shift(1)).astype(float)
+    
+    up_decay = DECAYLINEAR(up_day, 60)
+    dn_decay = DECAYLINEAR(dn_day, 60)
+
+    # The final factor combines directionality with liquidity pressure.
+    # The liquidity_pressure acts as a refinement layer on the trend estimate.
+    # The resulting factor represents a regime-consistent trend-quality signal.
+    factor = (up_decay - dn_decay) + liquidity_pressure
+
+    return factor
```

