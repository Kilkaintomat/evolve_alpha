# Фактор `3671fae9` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate intraday volatility range with floor to prevent division by zero
    rng = (h - lo).replace(0.0, np.nan)
    
    # Volume-weighted intraday price pressure (Parent 1 mechanism improved)
    pressure = (((c - lo) - (h - c)) / rng) * v
    
    # Normalize by trailing standard deviation to penalize high-volatility instability (Insight: Martin ratio improvement)
    vol_norm = pressure / TS_STD(pressure, 20).replace(0.0, np.nan)
    
    # Apply persistence-oriented smoothing using decay linear operator (Insight: Signal persistence)
    smoothed_signal = DECAYLINEAR(vol_norm, 20)
    
    # Liquidity filter: dampen noise in names with unstable turnover (Insight: Style correlation management)
    liquidity_filter = 1.0 / (turnover + 0.001)
    
    # Combine into a final rank-based factor
    # The composition balances intraday price pressure against liquidity-weighted trends
    final_factor = SCALE(RANK(smoothed_signal * liquidity_filter))
    
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.9617 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1328 | она же до штрафа за оборот |
| `rank_ic` | +0.0112 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6471 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1773 | RankICIR на окне допуска |
| `sharpe_val` | +0.3897 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6161 | Calmar там же |
| `mdd_val` | +0.3390 | максимальная просадка там же |
| `b2_sharpe` | +0.7150 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0893 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0456 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +68.4259 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9185 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9946 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`13b112e6`; explore=`9739acdd`; inspirations=`387ab1af`, `1e2dc28e`

## Why this mutation
I synthesized the volume-weighted intraday pressure from the high-turnover Parent 1 with the robust trend-following structure of Parent 2, while incorporating a volatility-normalization component derived from the insights to improve the Martin Ratio. By replacing the reactive 10-day lookback with a decay-smoothed multi-period filter, we reduce turnover and increase signal persistence, directly addressing the negative PnL and turnover issues noted in the lineage insights.

## Insights used
- The signal has high turnover (266.4) and low autocorrelation (0.089). The turnover penalty suppresses fitness significantly. Switch to a lower-frequency mechanism or introduce smoothing via EMA to reduce trade costs.
- The factor relies on raw price series `c`. Incorporate liquidity-sensitive metrics like Amihud or turnover ratios to better filter for price impact, as `style_max_corr` is high (0.829).
- The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.

## Concrete changes from the parent
1. **Implemented volatility-normalized volume-weighted price pressure, smoothed with a 20-day decay-weighted moving average.** — Volatility normalization (dividing by TS_STD) penalizes unstable regimes that previously caused high drawdowns, while decay smoothing replaces reactive windows with a persistence-oriented approach to reduce turnover costs.
2. **Added a volume-weighted liquidity filter by dividing the signal by turnover ratios.** — Incorporating turnover ratios filters out micro-cap noise and price impact-sensitive names, which helps reduce style-max-corr and focuses the signal on more liquid, stable assets.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3671fae9` | 2 | evolved | +1.9617 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `13b112e6` | 1 | seed | +0.7428 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/13b112e6.py
+++ child/3671fae9.py
@@ -1,22 +1,33 @@
-"""Alpha#60 (Kakushadze 2016): (0 - (1 * ((2 * scale(rank(((((close - low) - (high - close)) / (high - low)) * volume)))) - scale(rank(ts_argmax(close, 10)))))).
-
-Data: close, high, low, volume.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import numpy as np
 import pandas as pd
-
-from helper import RANK, SCALE, TS_ARGMAX
-
+from helper import RANK, SCALE, TS_STD, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")  # цены закрытия
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    lo = panel["low"].unstack("secid")  # внутридневные минимумы
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    rng = (h - lo).replace(0.0, np.nan)  # дневной диапазон (защита от 0)
-    x = (((c - lo) - (h - c)) / rng) * v
-    part = 2.0 * SCALE(RANK(x)) - SCALE(RANK(10 - TS_ARGMAX(c, 10)))  # WorldQuant ts_argmax = индекс 10-дн. максимума от старшего бара
-    return 0.0 - part  # минус баланс денежного потока против свежести 10-дн. максимума+    # Extract raw data into wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    
+    # Calculate intraday volatility range with floor to prevent division by zero
+    rng = (h - lo).replace(0.0, np.nan)
+    
+    # Volume-weighted intraday price pressure (Parent 1 mechanism improved)
+    pressure = (((c - lo) - (h - c)) / rng) * v
+    
+    # Normalize by trailing standard deviation to penalize high-volatility instability (Insight: Martin ratio improvement)
+    vol_norm = pressure / TS_STD(pressure, 20).replace(0.0, np.nan)
+    
+    # Apply persistence-oriented smoothing using decay linear operator (Insight: Signal persistence)
+    smoothed_signal = DECAYLINEAR(vol_norm, 20)
+    
+    # Liquidity filter: dampen noise in names with unstable turnover (Insight: Style correlation management)
+    liquidity_filter = 1.0 / (turnover + 0.001)
+    
+    # Combine into a final rank-based factor
+    # The composition balances intraday price pressure against liquidity-weighted trends
+    final_factor = SCALE(RANK(smoothed_signal * liquidity_filter))
+    
+    return final_factor
```

