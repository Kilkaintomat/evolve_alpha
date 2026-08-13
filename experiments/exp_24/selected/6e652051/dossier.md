# Фактор `6e652051` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series: close price, vwap, and market returns
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    # Calculate VWAP-to-Close deviation as a proxy for microstructure pressure
    # High deviation implies potential mean reversion or momentum exhaustion
    dev = (c - v) / c
    # Normalize by trailing 20-day volatility to penalize erratic/volatile price behavior
    # This helps in filtering for more stable, quality price-volume signals
    std = TS_STD(dev, 20)
    norm_dev = dev / (std + 1e-12)
    # Smooth the signal across a 20-day window to reduce turnover and increase rank persistence
    # DECAYLINEAR prioritizes more recent information while damping high-frequency noise
    smoothed_alpha = DECAYLINEAR(norm_dev, 20)
    # Residualize the factor against the market return to isolate individual stock alpha
    # This mitigates beta-exposure bias which often hurts Sharpe in long-short analysis
    beta = REGBETA(smoothed_alpha, mkt, 250)
    factor = smoothed_alpha - beta.shift(1) * mkt
    return factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5987 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.7733 | она же до штрафа за оборот |
| `rank_ic` | +0.0081 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0547 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1879 | RankICIR на окне допуска |
| `sharpe_val` | +0.7520 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8647 | Calmar там же |
| `mdd_val` | +0.3566 | максимальная просадка там же |
| `b2_sharpe` | +1.9025 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3152 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0184 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +69.8505 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9290 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9945 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`9739acdd`; explore=`1e2dc28e`; inspirations=`387ab1af`, `f7f7e417`

## Why this mutation
I am combining price-volume microstructure insights with a longer-horizon decay mechanism to stabilize turnover while maintaining signal strength. By integrating a VWAP-to-Close deviation normalized by rolling volatility, I target the microstructure mispricing while mitigating the high-turnover failure identified in existing lineage.

## Insights used
- The current momentum factor (20-day return SMA) exhibits extremely high autocorrelation (0.995). Replace standard price momentum with volume-conditioned anomalies to reduce style overlap and improve signal freshness.
- The factor has high turnover (209.3) and low autocorrelation (0.45), wasting performance on costs. Introduce a DECAYLINEAR smoothing to reduce churn and increase rank autocorrelation toward 0.9.
- The factor ignores market-residualization. Subtract beta-weighted market returns (REGBETA) to isolate stock-specific skill, addressing the negative b2_net_pnl and b2_sharpe performance.

## Concrete changes from the parent
1. **Integrated a VWAP-to-Close price deviation signal smoothed via DECAYLINEAR to improve information horizon.** — This targets price-volume microstructure frictions rather than raw price trends, reducing style overlap with standard momentum while providing a more stable, slower-churn signal.
2. **Added a market-residualization step using REGBETA to isolate idiosyncratic alpha.** — This directly addresses the poor beta-neutral performance observed in the lineage by removing market-driven noise from the raw signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6e652051` | 2 | evolved | +1.5987 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9739acdd` | 1 | seed | +2.1318 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9739acdd.py
+++ child/6e652051.py
@@ -1,12 +1,24 @@
-"""GTJA #135: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
-from seed_pools.ops import SMA_CN
-
+from helper import REGBETA, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return SMA_CN(SHIFT(c / SHIFT(c, 20), 1), 20, 1)+    # Extract panel series: close price, vwap, and market returns
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    # Calculate VWAP-to-Close deviation as a proxy for microstructure pressure
+    # High deviation implies potential mean reversion or momentum exhaustion
+    dev = (c - v) / c
+    # Normalize by trailing 20-day volatility to penalize erratic/volatile price behavior
+    # This helps in filtering for more stable, quality price-volume signals
+    std = TS_STD(dev, 20)
+    norm_dev = dev / (std + 1e-12)
+    # Smooth the signal across a 20-day window to reduce turnover and increase rank persistence
+    # DECAYLINEAR prioritizes more recent information while damping high-frequency noise
+    smoothed_alpha = DECAYLINEAR(norm_dev, 20)
+    # Residualize the factor against the market return to isolate individual stock alpha
+    # This mitigates beta-exposure bias which often hurts Sharpe in long-short analysis
+    beta = REGBETA(smoothed_alpha, mkt, 250)
+    factor = smoothed_alpha - beta.shift(1) * mkt
+    return factor
```

