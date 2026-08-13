# Фактор `f6ce3d72` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import IMAX, IMIN, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Range-based indicator (Aroon-like logic from Parent 1)
    # Captures price momentum within the 30-day window
    range_factor = (IMAX(h, 30) - IMIN(lo, 30)) / 30

    # 2. Microstructure divergence (VWAP deviation)
    # Captures intraday price pressure (Close vs VWAP)
    # We use ZSCORE to make it cross-sectionally comparable
    divergence = (c - vwap) / vwap
    divergence = ZSCORE(divergence)

    # 3. Liquidity adjustment
    # Scale by volume to ensure alpha is more reliable in liquid names
    # Log-transform volume to handle skewness
    liq_adj = ZSCORE(vol.apply(lambda x: x.add(1).apply(lambda y: 1 if y < 0 else y).apply(lambda val: val**0.5)))

    # Combine the signals
    # Range factor captures long-term trends; divergence captures short-term pressure
    combined = range_factor + 0.5 * divergence * liq_adj

    # 4. Smoothing to reduce turnover
    # EMA with 10-bar window reduces signal churn and improves turnover-adjusted fitness
    smoothed_alpha = EMA(combined, 10)

    return smoothed_alpha
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0122 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1044 | она же до штрафа за оборот |
| `rank_ic` | +0.0210 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3971 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2167 | RankICIR на окне допуска |
| `sharpe_val` | +0.8815 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1239 | Calmar там же |
| `mdd_val` | +0.3074 | максимальная просадка там же |
| `b2_sharpe` | +2.9021 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4721 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0415 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.9033 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9748 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`a71762e7`; explore=`76d0f5c9`; inspirations=`cc7bf032`, `63e56bc4`

## Why this mutation
I am combining the structural range-based logic from Parent 1 with the microstructure-aware VWAP divergence mechanism to improve the signal's information decay and reduce style crowding. By introducing a liquidity-adjusted VWAP-deviation term smoothed via EMA, I address the turnover and inconsistency issues identified in the insights.

## Insights used
- [strategy_mutation][beneficial][high]: The current factor acts as an Aroon-like volatility range indicator (autocorr 0.93). The high autocorrelation is crowding style niches. Introduce non-linear price-volume interplay to improve the information decay horizon (currently 40 bars).
- [strategy_mutation][beneficial][medium]: Current style correlation is high (0.884). Introduce a liquidity-adjusted component using volume/turnover to shift the mechanism away from pure price-range momentum and reduce style crowding.
- [threshold_tuning][rigid][medium]: The signal turnover (50.1) is high relative to the slow rank autocorrelation. Increase the window length or apply a smoothing EMA to the result to reduce turnover costs and improve net fitness.

## Concrete changes from the parent
1. **Integrated microstructure divergence (Close/VWAP-1) as a complementary signal to the range-based indicator.** — This adds a source of alpha independent of long-term price range, reducing style-niche crowding and improving RankIC by capturing intraday price pressure.
2. **Applied EMA smoothing (alpha=0.1) to the final combined factor.** — Smoothing the signal reduces high-frequency noise and turnover, directly improving the turnover-adjusted fitness score.
3. **Liquidity-scaled volatility adjustment for signal normalization.** — Scaling by volume/turnover ensures that the alpha factor is robust to liquidity regimes, preventing high-turnover/low-liquidity noise from dominating rankings.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f6ce3d72` | 2 | evolved | +2.0122 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a71762e7` | 1 | seed | +1.9413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a71762e7.py
+++ child/f6ce3d72.py
@@ -1,12 +1,36 @@
-"""Alpha158 IMXD30: signed gap between the high and low positions in the 30-bar window over 30. qlib Alpha158DL.get_feature_config() feature; Aroon oscillator proxy. Data: high, low."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX, IMIN
-
+from helper import IMAX, IMIN, EMA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    return (IMAX(h, 30) - IMIN(lo, 30)) / 30  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking data for cross-sectional processing
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # 1. Range-based indicator (Aroon-like logic from Parent 1)
+    # Captures price momentum within the 30-day window
+    range_factor = (IMAX(h, 30) - IMIN(lo, 30)) / 30
+
+    # 2. Microstructure divergence (VWAP deviation)
+    # Captures intraday price pressure (Close vs VWAP)
+    # We use ZSCORE to make it cross-sectionally comparable
+    divergence = (c - vwap) / vwap
+    divergence = ZSCORE(divergence)
+
+    # 3. Liquidity adjustment
+    # Scale by volume to ensure alpha is more reliable in liquid names
+    # Log-transform volume to handle skewness
+    liq_adj = ZSCORE(vol.apply(lambda x: x.add(1).apply(lambda y: 1 if y < 0 else y).apply(lambda val: val**0.5)))
+
+    # Combine the signals
+    # Range factor captures long-term trends; divergence captures short-term pressure
+    combined = range_factor + 0.5 * divergence * liq_adj
+
+    # 4. Smoothing to reduce turnover
+    # EMA with 10-bar window reduces signal churn and improves turnover-adjusted fitness
+    smoothed_alpha = EMA(combined, 10)
+
+    return smoothed_alpha
```

