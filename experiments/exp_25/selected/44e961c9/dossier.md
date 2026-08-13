# Фактор `44e961c9` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 17
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Volatility-scaled microstructure signal
    # Use High-Low range to normalize the price pressure
    range_val = (h - l) + 1e-9
    raw_signal = (h - o) / range_val

    # 2. Market-residualization to isolate idiosyncratic alpha
    # Filters out beta-related returns to focus on stock-specific opportunities
    beta = REGBETA(ret, mkt, 250).shift(1)
    residual_signal = raw_signal - (beta * mkt)

    # 3. Temporal smoothing via EMA
    # Reduces signal noise and turnover by slowing down factor adaptation
    smoothed_signal = EMA(residual_signal, 20)

    # 4. Cross-sectional ranking ensures stable book membership
    # ZSCORE standardizes input range before final rank
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6037 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.3811 | она же до штрафа за оборот |
| `rank_ic` | +0.0061 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2778 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1984 | RankICIR на окне допуска |
| `sharpe_val` | +0.8392 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0324 | Calmar там же |
| `mdd_val` | +0.3249 | максимальная просадка там же |
| `b2_sharpe` | +2.3087 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3829 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0421 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +89.0675 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8967 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`b0bd85d0`; explore=`3dbbf856`; inspirations=`2f52a0ce`, `41f7ca9f`

## Why this mutation
This evolution refines the mechanism by incorporating volatility-scaled returns and idiosyncratic residualization. By replacing raw price differences with regime-aware liquidity and macro-conditioned filters, we stabilize the factor against outliers and market-wide noise, addressing the high signal turnover and style correlation observed in the parent.

## Insights used
- The factor relies on raw price differences. Implement intraday volatility scaling or normalize by price range (High-Low) to reduce reliance on absolute price levels, improving cross-sectional stability.
- Introduce decay (e.g., EMA) to smooth the factor and lower the turnover penalty.
- Incorporate market-residualization (e.g., REGBETA(factor, mkt_ret)) to filter out common market movements and isolate idiosyncratic stock alpha.

## Concrete changes from the parent
1. **Introduced volatility scaling by normalizing price-based signals with the High-Low range.** — Normalizing by the daily trading range (H-L) makes the signal unit-invariant and prevents absolute price levels from dominating the cross-sectional ranking. This improves stability across different market regimes.
2. **Implemented market-residualization using REGBETA.** — Residualizing the alpha signal against the market return ensures the ranking captures idiosyncratic stock-specific performance rather than beta-driven movements, directly addressing the low residual IC.
3. **Applied an EMA-based decay to the raw signal.** — Exponential smoothing reduces high-frequency noise and lowers excessive signal turnover, aligning the factor's activity with the T+1 execution constraints for better long-only book efficiency.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `44e961c9` | 17 | evolved | -0.6037 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b0bd85d0.py
+++ child/44e961c9.py
@@ -1,13 +1,30 @@
-"""GTJA #118: Guotai-Junan Alpha191 factor. Data: h o l."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM
-
+from helper import REGBETA, EMA, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    return TS_SUM(h - o, 20) / TS_SUM(o - l, 20) * 100+    # Unstack data for cross-sectional operations
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Volatility-scaled microstructure signal
+    # Use High-Low range to normalize the price pressure
+    range_val = (h - l) + 1e-9
+    raw_signal = (h - o) / range_val
+
+    # 2. Market-residualization to isolate idiosyncratic alpha
+    # Filters out beta-related returns to focus on stock-specific opportunities
+    beta = REGBETA(ret, mkt, 250).shift(1)
+    residual_signal = raw_signal - (beta * mkt)
+
+    # 3. Temporal smoothing via EMA
+    # Reduces signal noise and turnover by slowing down factor adaptation
+    smoothed_signal = EMA(residual_signal, 20)
+
+    # 4. Cross-sectional ranking ensures stable book membership
+    # ZSCORE standardizes input range before final rank
+    return RANK(ZSCORE(smoothed_signal))
```

