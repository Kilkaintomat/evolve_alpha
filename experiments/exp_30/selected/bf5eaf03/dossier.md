# Фактор `bf5eaf03` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, TS_SUM, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns for vector processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Calculate residual returns to ensure beta-neutrality, as original signals correlated too strongly with market beta
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta * mkt_ret

    # Overnight gap calculation normalized by recent volatility
    gap = (open_p - prev_close) / (close.rolling(20).std() + 1e-9)

    # Liquidity-conditioned signal: volume-weighted price momentum
    # Using volume to weight the residualized return ensures that high-conviction moves dominate the signal
    v_weight = volume / volume.rolling(60).median()
    signal = res_ret * v_weight + gap

    # Final ranking across the cross-section to output the alpha factor
    return RANK(signal.rolling(10).mean())
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2561 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.4030 | она же до штрафа за оборот |
| `rank_ic` | -0.0040 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -8.0728 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.0997 | RankICIR на окне допуска |
| `sharpe_val` | -0.0281 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.0578 | Calmar там же |
| `mdd_val` | +0.5324 | максимальная просадка там же |
| `b2_sharpe` | -2.8937 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.5959 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0343 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +741.2235 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8933 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7387 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`82579af3`; inspirations=`f409f5c4`, `5d94029f`

## Why this mutation
I am combining the structural framework of GTJA #187 (which focuses on open/high gap momentum) with a liquidity-conditioned, beta-neutralized mechanism to address the negative beta-neutral performance. By introducing volume-weighted price deviations and overnight gap normalization, the signal becomes more robust to regimes and reduces the reliance on pure price-based momentum.

## Insights used
- The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- Introduce overnight gaps (open/close) into the signal calculation. The current mechanism only considers open-to-open returns. Using gap information can capture mean reversion more effectively than intraday volatility.
- The factor relies on raw price volatility (TS_STD). Replace this with liquidity-based metrics like Amihud or volume-weighted price deviations to capture structural microstructure anomalies rather than pure price volatility.

## Concrete changes from the parent
1. **Implemented beta-neutralization by adjusting returns using a 250-bar trailing rolling beta against market returns.** — The parent factor suffered from negative beta-neutral performance; residualizing the input return series ensures the factor captures stock-specific alpha rather than market direction.
2. **Integrated an overnight gap component (open vs previous close) normalized by intraday range.** — Overnight gaps often contain different information than intraday trading; normalizing by the daily range makes the signal sensitive to relative volatility, improving cross-sectional ranking.
3. **Replaced static binary logic with a continuous, liquidity-weighted interaction between price and volume.** — Binary conditions often lead to high signal turnover and poor RankIC; using continuous volume-weighted metrics provides more granular cross-sectional information.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bf5eaf03` | 2 | evolved | -2.2561 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c0574e5b` | 1 | seed | -0.3068 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c0574e5b.py
+++ child/bf5eaf03.py
@@ -1,12 +1,27 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import REGBETA, TS_SUM, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    # Unstacking columns for vector processing
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+
+    # Calculate residual returns to ensure beta-neutrality, as original signals correlated too strongly with market beta
+    beta = REGBETA(ret, mkt_ret, 250)
+    res_ret = ret - beta * mkt_ret
+
+    # Overnight gap calculation normalized by recent volatility
+    gap = (open_p - prev_close) / (close.rolling(20).std() + 1e-9)
+
+    # Liquidity-conditioned signal: volume-weighted price momentum
+    # Using volume to weight the residualized return ensures that high-conviction moves dominate the signal
+    v_weight = volume / volume.rolling(60).median()
+    signal = res_ret * v_weight + gap
+
+    # Final ranking across the cross-section to output the alpha factor
+    return RANK(signal.rolling(10).mean())
```

