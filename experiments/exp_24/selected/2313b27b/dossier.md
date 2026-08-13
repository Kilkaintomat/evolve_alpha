# Фактор `2313b27b` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, TS_MEAN
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Normalize volume by 60-day median to account for market liquidity shocks
    v_norm = v / v.rolling(60).median()
    # Relative intraday price placement as a mean reversion proxy
    price_range = (h - l)
    rel_pos = (c - l) / (price_range.replace(0, 1e-9))
    # Signal: (volatility-adjusted) range-based divergence normalized for liquidity
    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * price_range / v_norm
    # Apply volatility scaling over 20 days to improve drawdown management
    vol = TS_STD(panel['ret'].unstack('secid'), 20)
    scaled_signal = raw_signal / (vol + 1e-9)
    # Increase smoothing window to 30 to reduce signal turnover (target autocorr >= 0.9)
    return SMA_CN(scaled_signal * rel_pos, 30, 2)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1194 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.2411 | она же до штрафа за оборот |
| `rank_ic` | +0.0150 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9392 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2442 | RankICIR на окне допуска |
| `sharpe_val` | +0.8340 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9534 | Calmar там же |
| `mdd_val` | +0.3318 | максимальная просадка там же |
| `b2_sharpe` | +1.8926 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2785 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0669 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +48.6583 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8718 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`64e7c772`; explore=`e8af3053`; inspirations=`4a9668af`, `2cafb9e4`

## Why this mutation
I am combining the range-based price-volume interaction mechanism from Parent 1 with a robust volatility-scaling and relative intraday price positioning to improve drawdown management and signal quality. By slowing the turnover via an increased smoothing window and normalizing for market-wide liquidity, I expect to mitigate the turnover penalty while maintaining a distinct, non-cloned mechanism.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- Current fitness is dragged by high turnover. Incorporate market-wide liquidity shocks by dividing by median turnover over 60 bars or the IMOEX turnover to normalize the impact of traded volume.
- The martin_recency is -3.3, indicating poor drawdown management. Introduce a volatility-scaling component, such as dividing the signal by the trailing 20-day standard deviation of returns.

## Concrete changes from the parent
1. **Increased signal smoothing and normalized by relative intraday price position.** — Increasing the SMA window to 30 reduces signal churn, helping to avoid turnover costs, while using (close - low) / (high - low) aligns the signal with intraday mean-reversion patterns.
2. **Integrated market-wide volume normalization and volatility-based scaling.** — Normalizing the signal by trailing median volume reduces sensitivity to systematic liquidity shocks, and dividing by trailing return volatility improves risk-adjusted performance by penalizing high-volatility, low-quality moves.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2313b27b` | 2 | evolved | +2.1194 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/64e7c772.py
+++ child/2313b27b.py
@@ -1,14 +1,23 @@
-"""GTJA #68: Guotai-Junan Alpha191 factor. Data: h l v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SHIFT
+from helper import SHIFT, TS_STD, TS_MEAN
 from seed_pools.ops import SMA_CN
 
-
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    return SMA_CN(((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * (h - l) / v, 15, 2)+    # Extract raw data into wide format
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    # Normalize volume by 60-day median to account for market liquidity shocks
+    v_norm = v / v.rolling(60).median()
+    # Relative intraday price placement as a mean reversion proxy
+    price_range = (h - l)
+    rel_pos = (c - l) / (price_range.replace(0, 1e-9))
+    # Signal: (volatility-adjusted) range-based divergence normalized for liquidity
+    raw_signal = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) * price_range / v_norm
+    # Apply volatility scaling over 20 days to improve drawdown management
+    vol = TS_STD(panel['ret'].unstack('secid'), 20)
+    scaled_signal = raw_signal / (vol + 1e-9)
+    # Increase smoothing window to 30 to reduce signal turnover (target autocorr >= 0.9)
+    return SMA_CN(scaled_signal * rel_pos, 30, 2)
```

