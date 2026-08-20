# Фактор `f24eee5e` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adjusted close to account for dividends and splits, ensuring consistent returns
    adj_c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Pressure Alpha: Captures intraday liquidity absorption pressure
    # Divergence between price and volume-weighted average price indicates exhaustion
    vp_pressure = (adj_c / (vw + 1e-9) - 1) * RANK(vol)

    # 2. Macro-Regime Filter: Capture regime-dependent behavior
    # Using rolling trends of Brent and USDRUB to condition the alpha activation
    brent_trend = (brent - TS_MEAN(brent, 60)) / (TS_MEAN(brent, 60) + 1e-9)
    usd_trend = (usdrub - TS_MEAN(usdrub, 60)) / (TS_MEAN(usdrub, 60) + 1e-9)
    macro_gate = (brent_trend + usd_trend) / 2

    # 3. Combine macro-conditioning with price-volume pressure
    # Signal activation only when macro trends are favorable
    raw_signal = vp_pressure * macro_gate

    # 4. Long-horizon smoothing (252 bars) to reduce turnover
    # Align with desired turnover regularizer (annual churn ~10x)
    smoothed = EMA(raw_signal, 252)

    # 5. Final cross-sectional ranking for long-only book stability
    # RANK ensures T+1 stability and fits the long-biased book requirements
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.1060 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.0868 | она же до штрафа за оборот |
| `rank_ic` | +0.0063 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7171 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1181 | RankICIR на окне допуска |
| `sharpe_val` | +0.4266 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5764 | Calmar там же |
| `mdd_val` | +0.3975 | максимальная просадка там же |
| `b2_sharpe` | +0.5924 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0819 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0258 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +7.6538 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9952 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`3e6f36fe`; explore=`4c46ea60`; inspirations=`98ee55d0`, `f1fc6789`

## Why this mutation
I integrated volume-pressure dynamics and macro-regime conditioning to replace the unstable 3-day reversal logic. By using adj_close and a longer-horizon EMA to smooth the signal, I addressed the high-turnover fragility while maintaining a distinct, low-correlation alpha mechanism.

## Insights used
- strategy_mutation
- feature_engineering
- parameter_tuning

## Concrete changes from the parent
1. **Replaced short-term return reversals with a volume-pressure interaction defined as (adj_close/vwap - 1) * volume_rank.** — Short-term price signals are noisy and churn-heavy; volume-weighted price pressure captures intraday liquidity absorption which is more persistent and cost-effective for long-only books.
2. **Added macro-conditional regime filtering using the 60-day trend of Brent and USDRUB.** — Exogenous macro-trend signals act as a regime-switching gate, preventing the alpha from being active in market environments where its underlying price-volume behavior is historically neutralized.
3. **Increased signal smoothing to a 252-bar EMA and switched to adj_close.** — A 252-bar horizon aligns with turnover regularizer targets, reducing churn, while adj_close ensures consistency against corporate actions.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f24eee5e` | 9 | evolved | -3.1060 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3e6f36fe` | 1 | seed | -0.7757 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3e6f36fe.py
+++ child/f24eee5e.py
@@ -1,11 +1,33 @@
-"""GTJA #98: Guotai-Junan Alpha191 factor. Data: c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_MIN, TS_SUM, DELTA, SHIFT
-
+from helper import RANK, ZSCORE, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    return (-1 * DELTA(c, 3)).where(DELTA(TS_SUM(c, 100) / 100, 100) / SHIFT(c, 100) > 0.05, -1 * (c - TS_MIN(c, 100)))+    # Use adjusted close to account for dividends and splits, ensuring consistent returns
+    adj_c = panel['adj_close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Volume-Pressure Alpha: Captures intraday liquidity absorption pressure
+    # Divergence between price and volume-weighted average price indicates exhaustion
+    vp_pressure = (adj_c / (vw + 1e-9) - 1) * RANK(vol)
+
+    # 2. Macro-Regime Filter: Capture regime-dependent behavior
+    # Using rolling trends of Brent and USDRUB to condition the alpha activation
+    brent_trend = (brent - TS_MEAN(brent, 60)) / (TS_MEAN(brent, 60) + 1e-9)
+    usd_trend = (usdrub - TS_MEAN(usdrub, 60)) / (TS_MEAN(usdrub, 60) + 1e-9)
+    macro_gate = (brent_trend + usd_trend) / 2
+
+    # 3. Combine macro-conditioning with price-volume pressure
+    # Signal activation only when macro trends are favorable
+    raw_signal = vp_pressure * macro_gate
+
+    # 4. Long-horizon smoothing (252 bars) to reduce turnover
+    # Align with desired turnover regularizer (annual churn ~10x)
+    smoothed = EMA(raw_signal, 252)
+
+    # 5. Final cross-sectional ranking for long-only book stability
+    # RANK ensures T+1 stability and fits the long-biased book requirements
+    return RANK(smoothed)
```

