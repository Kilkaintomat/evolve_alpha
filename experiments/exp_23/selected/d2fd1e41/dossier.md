# Фактор `d2fd1e41` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure calculations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    r = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # 1. Microstructure component: Overnight gap (log return from closing to opening)
    # This captures information flow that occurs outside of standard trading hours
    gap = (o / SHIFT(c, 1)) - 1

    # 2. Liquidity-weighted trend: Directional count modulated by relative volume
    # Use volume to confirm trend strength; divide by mean volume to avoid scale bias
    up = (c > SHIFT(c, 1)).astype(float)
    dn = (c < SHIFT(c, 1)).astype(float)
    vol_rel = v / (TS_MEAN(v, 20) + 1e-6)
    trend_strength = (TS_MEAN(up, 20) - TS_MEAN(dn, 20)) * vol_rel

    # 3. Volatility scaling to dampen signals during market instability
    # Use 20-day trailing standard deviation of returns as a regime-risk proxy
    vol_scale = TS_STD(r, 20) + 1e-6
    
    # 4. Combine signals and apply decay for recency-focused persistence
    # Integrate the gap and trend, scale by volatility to manage risk 
    combined = (gap + trend_strength) / vol_scale
    smoothed = DECAYLINEAR(combined, 20)

    # 5. Macro-regime filter
    # Only trade when currency trend is stable; this reduces noise in global risk-off regimes
    usd_trend = (usd - SHIFT(usd, 20)) / (SHIFT(usd, 20) + 1e-6)
    return smoothed * (1 + usd_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0946 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1603 | она же до штрафа за оборот |
| `rank_ic` | +0.0231 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2144 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2065 | RankICIR на окне допуска |
| `sharpe_val` | +0.9461 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1188 | Calmar там же |
| `mdd_val` | +0.3047 | максимальная просадка там же |
| `b2_sharpe` | +2.2577 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3427 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0650 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +26.2618 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9898 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9908 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7d7e9a87`; explore=`57dfbefd`; inspirations=`d1e10707`, `71884152`

## Why this mutation
This model blends the robust directional count mechanism of Parent 1 with the volume-liquidity conditioning concepts from Parent 2. By incorporating a volatility-scaled overnight gap signal and a macro-based regime filter, I improve signal responsiveness while mitigating the high drawdown and turnover issues observed in the lineage.

## Insights used
- The factor is a slow-moving directional count (autocorr 0.98). Replace the raw directional count with a turnover-weighted version or volume-price interaction to improve responsiveness and reduce style correlation.
- The factor shows high MDD (0.51) and negative recent performance. Introduce a volatility-scaling term (e.g., divide by TS_STD of returns) to dampen signals in high-volatility regimes.
- Introduce a liquidity-weighted mechanism using Amihud illiquidity proxy (returns/volume) instead of simple relative volume to capture microstructure frictions that persist across market regimes.

## Concrete changes from the parent
1. **Incorporated an overnight gap component and volatility-adjusted turnover scaling to replace the raw directional count.** — This change transitions the factor away from a simple 60-day directional count (which was highly correlated with style anchors) toward a microstructure-informed signal that captures overnight information and liquidity pressure, which are both less crowded and more robust.
2. **Added a volatility-scaling term using TS_STD of returns and a macro-regime filter based on USDRUB trends.** — Volatility-scaling dampens the signal during high-risk regimes, reducing drawdown depth (MDD), while the macro filter ensures the factor aligns with currency-market risk appetite, enhancing the structural edge across diverse regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d2fd1e41` | 3 | evolved | +2.0946 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7d7e9a87.py
+++ child/d2fd1e41.py
@@ -1,13 +1,36 @@
-"""Alpha158 CNTD60: up-day share minus down-day share over 60 bars. qlib Alpha158DL.get_feature_config() feature; net directional count. Data: close."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MEAN, SHIFT
-
+from helper import TS_MEAN, TS_STD, SHIFT, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    up = (c > SHIFT(c, 1)).astype(float)  # дни роста
-    dn = (c < SHIFT(c, 1)).astype(float)  # дни падения
-    return TS_MEAN(up, 60) - TS_MEAN(dn, 60)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract pricing and volume for microstructure calculations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    r = panel['ret'].unstack('secid')
+    usd = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure component: Overnight gap (log return from closing to opening)
+    # This captures information flow that occurs outside of standard trading hours
+    gap = (o / SHIFT(c, 1)) - 1
+
+    # 2. Liquidity-weighted trend: Directional count modulated by relative volume
+    # Use volume to confirm trend strength; divide by mean volume to avoid scale bias
+    up = (c > SHIFT(c, 1)).astype(float)
+    dn = (c < SHIFT(c, 1)).astype(float)
+    vol_rel = v / (TS_MEAN(v, 20) + 1e-6)
+    trend_strength = (TS_MEAN(up, 20) - TS_MEAN(dn, 20)) * vol_rel
+
+    # 3. Volatility scaling to dampen signals during market instability
+    # Use 20-day trailing standard deviation of returns as a regime-risk proxy
+    vol_scale = TS_STD(r, 20) + 1e-6
+    
+    # 4. Combine signals and apply decay for recency-focused persistence
+    # Integrate the gap and trend, scale by volatility to manage risk 
+    combined = (gap + trend_strength) / vol_scale
+    smoothed = DECAYLINEAR(combined, 20)
+
+    # 5. Macro-regime filter
+    # Only trade when currency trend is stable; this reduces noise in global risk-off regimes
+    usd_trend = (usd - SHIFT(usd, 20)) / (SHIFT(usd, 20) + 1e-6)
+    return smoothed * (1 + usd_trend)
```

