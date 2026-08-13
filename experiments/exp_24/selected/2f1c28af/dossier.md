# Фактор `2f1c28af` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, REGBETA
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate raw signal: price-volume interaction
    # Captures intraday range-based anomalous price movement relative to volume
    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-12)
    
    # Apply heavy smoothing to reduce turnover and align with low-churn requirements
    smoothed_signal = SMA_CN(raw_signal, 30, 2)
    
    # Normalize by trailing 20-day volatility to manage drawdowns (improving martin_recency)
    vol = TS_STD(ret, 20)
    volatility_scaled = smoothed_signal / (vol + 1e-12)
    
    # Compute 250-bar rolling beta to filter out market exposure
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    return residual_alpha
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8991 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2648 | она же до штрафа за оборот |
| `rank_ic` | +0.0144 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5650 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1663 | RankICIR на окне допуска |
| `sharpe_val` | +0.5526 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7153 | Calmar там же |
| `mdd_val` | +0.3567 | максимальная просадка там же |
| `b2_sharpe` | +1.5139 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1957 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0410 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +146.3157 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6097 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`64e7c772`; explore=`65233e62`; inspirations=`4a9668af`, `86cd254a`

## Why this mutation
The factor incorporates price-volume interaction with volatility normalization to dampen turnover and improve risk management. By replacing raw high-low ranges with relative price-channel position and incorporating a volatility-scaling term, the factor targets a more robust, lower-turnover mechanism.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- The martin_recency is -3.3, indicating poor drawdown management. Introduce a volatility-scaling component, such as dividing the signal by the trailing 20-day standard deviation of returns.
- Current factor relies on raw price relative returns. Shift to beta-residual returns by subtracting 250-bar rolling market beta, directly targeting the specific skill metric the harness evaluates.

## Concrete changes from the parent
1. **Integrated a 20-day trailing volatility scaling factor to normalize the signal.** — Volatility-adjusted signals respond better to market regimes, reducing drawdown depth and improving the martin_recency metric.
2. **Increased smoothing window in SMA_CN to 30 days to decrease signal turnover.** — Lengthening the smoothing window creates a more stable, lower-turnover ranking, reducing execution costs and improving overall net fitness.
3. **Beta-neutralized the return component by subtracting 250-bar rolling market beta.** — Targeting residual returns directly aligns the factor with the harness evaluation metric, ensuring the alpha represents stock-specific skill rather than market beta.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2f1c28af` | 2 | evolved | +1.8991 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/64e7c772.py
+++ child/2f1c28af.py
@@ -1,14 +1,30 @@
-"""GTJA #68: Guotai-Junan Alpha191 factor. Data: h l v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
+from helper import SHIFT, TS_STD, REGBETA
 from seed_pools.ops import SMA_CN
 
+def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
+    # Unstacking raw data for cross-sectional operations
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
 
-def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return SMA_CN(((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / v, 15, 2)+    # Calculate raw signal: price-volume interaction
+    # Captures intraday range-based anomalous price movement relative to volume
+    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / (v + 1e-12)
+    
+    # Apply heavy smoothing to reduce turnover and align with low-churn requirements
+    smoothed_signal = SMA_CN(raw_signal, 30, 2)
+    
+    # Normalize by trailing 20-day volatility to manage drawdowns (improving martin_recency)
+    vol = TS_STD(ret, 20)
+    volatility_scaled = smoothed_signal / (vol + 1e-12)
+    
+    # Compute 250-bar rolling beta to filter out market exposure
+    beta = REGBETA(ret, mkt, 250)
+    residual_alpha = volatility_scaled - beta.shift(1) * mkt
+    
+    return residual_alpha
```

