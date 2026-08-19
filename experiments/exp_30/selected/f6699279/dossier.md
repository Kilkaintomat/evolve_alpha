# Фактор `f6699279` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required fields for cross-sectional processing
    c = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    ret = adj.pct_change(fill_method=None)
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Beta-neutralize returns to isolate stock-specific skill
    # Use 250 bars to estimate stable beta
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt
    
    # Calculate liquidity-adjusted momentum using a 60-bar window
    # This captures structural trend instead of noisy short-term price variance
    # Using ZSCORE to provide continuous cross-sectional distribution
    momentum = ZSCORE(res_ret.rolling(60).mean())
    
    # Incorporate relative liquidity (Volume / ADV60) to avoid illiquid traps
    # This modulates the momentum score by local liquidity conditions
    adv = vol.rolling(60).mean()
    rel_vol = vol / adv
    
    # Combine momentum and liquidity into a final score
    # Smoothing with 20-bar EMA reduces signal churn and turnover penalty
    signal = (momentum * rel_vol).ewm(span=20, adjust=False).mean()
    
    # Return the ranked cross-section for the final signal
    return RANK(signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.0792 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.6709 | она же до штрафа за оборот |
| `rank_ic` | +0.0067 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.2905 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0422 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0308 | RankICIR на окне допуска |
| `sharpe_val` | +2.0639 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1565 | Calmar там же |
| `mdd_val` | +0.2900 | максимальная просадка там же |
| `b2_sharpe` | +1.9386 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +1.0738 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0230 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +236.6551 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9944 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9966 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
This model integrates long-window trend stability to reduce the excessive turnover seen in Parent 2 and incorporates beta-neutralization to address the harmful sensitivity identified in Parent 1. By replacing binary boolean logic with continuous Z-scored liquidity-adjusted momentum, we expect to stabilize rank-order persistence.

## Insights used
- Current turnover (330.8) and regularizer (0.827) are excessive, driving fitness negative despite positive RankIC. Reduce sensitivity by using smoothing (EMA or longer rolling windows) to decrease signal churn.
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- The boolean comparison (lhs < rhs) creates a binary factor which lacks cross-sectional nuance and contributes to the high turnover. Use ZSCORE or continuous RANK differences to provide a smooth gradient of expectations.

## Concrete changes from the parent
1. **Implemented beta-neutralization by subtracting the market-beta component from the asset returns.** — Beta-neutralization is essential for improving the quality of the long-short book and preventing market correlation from dominating the alpha. This stabilizes the net_pnl in beta-neutral regimes.
2. **Replaced binary boolean logic with a continuous liquidity-adjusted momentum score and applied Z-score normalization.** — Binary signals cause excessive turnover; continuous cross-sectional signals allow for more nuanced ranking and reduce the churn rate per bar, leading to lower turnover costs.
3. **Increased rolling window lengths for all time-series operations to 60-120 bars.** — Parent models suffered from short-term signal noise (e.g., 3-bar windows). Longer windows capture structural trends that persist beyond the execution lag, improving the information decay horizon.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f6699279` | 2 | evolved | +0.0792 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c0574e5b.py
+++ child/f6699279.py
@@ -1,12 +1,33 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import RANK, ZSCORE, TS_MEAN, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    # Unstack required fields for cross-sectional processing
+    c = panel['close'].unstack('secid')
+    adj = panel['adj_close'].unstack('secid')
+    ret = adj.pct_change(fill_method=None)
+    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # Beta-neutralize returns to isolate stock-specific skill
+    # Use 250 bars to estimate stable beta
+    beta = REGBETA(ret, mkt, 250)
+    res_ret = ret - beta.shift(1) * mkt
+    
+    # Calculate liquidity-adjusted momentum using a 60-bar window
+    # This captures structural trend instead of noisy short-term price variance
+    # Using ZSCORE to provide continuous cross-sectional distribution
+    momentum = ZSCORE(res_ret.rolling(60).mean())
+    
+    # Incorporate relative liquidity (Volume / ADV60) to avoid illiquid traps
+    # This modulates the momentum score by local liquidity conditions
+    adv = vol.rolling(60).mean()
+    rel_vol = vol / adv
+    
+    # Combine momentum and liquidity into a final score
+    # Smoothing with 20-bar EMA reduces signal churn and turnover penalty
+    signal = (momentum * rel_vol).ewm(span=20, adjust=False).mean()
+    
+    # Return the ranked cross-section for the final signal
+    return RANK(signal)
```

