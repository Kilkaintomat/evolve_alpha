# Фактор `8a07adbf` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    close_prev = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Beta-neutralize returns to isolate stock-specific skill
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Calculate overnight gap as a signal of overnight mean-reversion potential
    gap = (o - close_prev) / close_prev

    # Use 50-period volatility to identify regime-stable anomalies
    vol = TS_STD(res_ret, 50)

    # Combine signal components into a continuous rankable score
    # We use ZSCORE to normalize cross-sectional differences
    raw_alpha = ZSCORE(gap) - ZSCORE(vol)

    # Apply EMA smoothing to reduce rank churn and improve turnover regularizer
    # EMA window is 20 bars to balance responsiveness and stability
    smoothed_alpha = EMA(raw_alpha, 20)

    # Return RANK to ensure cross-sectional ordering
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1896 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6473 | она же до штрафа за оборот |
| `rank_ic` | +0.0065 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +9.6848 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1276 | RankICIR на окне допуска |
| `sharpe_val` | +1.0174 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5261 | Calmar там же |
| `mdd_val` | +0.3191 | максимальная просадка там же |
| `b2_sharpe` | -0.9340 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2912 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0432 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +334.7742 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9903 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`c0574e5b`; explore=`0e908435`; inspirations=`82579af3`, `cee72b8c`

## Why this mutation
I addressed the high turnover and binary-signal failure modes by replacing brittle boolean logic with a smoothed, continuous Z-scored rank difference. By integrating overnight gap information and beta-residualization, the factor captures structural microstructure anomalies while remaining stable at the hourly scale.

## Insights used
- Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC. Reduce sensitivity by using smoothing (EMA or longer rolling windows) to decrease signal churn.
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- Incorporate overnight gap information (close_prev to open_curr) to complement the intraday price action. The current factors only use intra-day prices, missing the mean-reversion opportunity often found in daily openings.

## Concrete changes from the parent
1. **Implemented a continuous signal transformation using Z-scored rank differences instead of boolean logic.** — Boolean gates create discontinuous, high-turnover signals. Switching to a continuous Z-scored difference provides a stable gradient of expectations, reducing signal churn and improving the RankIC.
2. **Beta-neutralized the price returns by subtracting the lagged market return scaled by trailing beta.** — The original factor lacked market-residual properties. Neutralizing with REGBETA(ret, mkt_ret, 250) reduces exposure to market noise and targets stock-specific skill.
3. **Introduced an overnight gap component and increased rolling windows from 5-20 to 50-100 bars.** — Short windows cause noise-driven turnover. Using 50-100 bars stabilizes the factor, while the gap component captures the mean-reversion anomalies present in daily open-to-close transitions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8a07adbf` | 2 | evolved | -0.1896 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c0574e5b.py
+++ child/8a07adbf.py
@@ -1,12 +1,32 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    # Unstack base data to wide format for cross-sectional operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    close_prev = c.shift(1)
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # Beta-neutralize returns to isolate stock-specific skill
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # Calculate overnight gap as a signal of overnight mean-reversion potential
+    gap = (o - close_prev) / close_prev
+
+    # Use 50-period volatility to identify regime-stable anomalies
+    vol = TS_STD(res_ret, 50)
+
+    # Combine signal components into a continuous rankable score
+    # We use ZSCORE to normalize cross-sectional differences
+    raw_alpha = ZSCORE(gap) - ZSCORE(vol)
+
+    # Apply EMA smoothing to reduce rank churn and improve turnover regularizer
+    # EMA window is 20 bars to balance responsiveness and stability
+    smoothed_alpha = EMA(raw_alpha, 20)
+
+    # Return RANK to ensure cross-sectional ordering
+    return RANK(smoothed_alpha)
```

