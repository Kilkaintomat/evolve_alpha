# Фактор `83e13785` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary liquidity and price data
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    # Macro context to provide non-momentum signal source
    usdrub = panel['usdrub'].unstack('secid')
    # Calculate liquidity-based price pressure: deviation from VWAP
    # High relative price to VWAP indicates excess demand or liquidity exhaustion
    pressure = (c - v) / c
    # Integrate macro-trend to modulate the factor signal
    # Using 60-day trend of USDRUB to condition the pressure signal
    macro_trend = usdrub / SHIFT(usdrub, 60)
    # Combine pressure with macro context
    raw_signal = pressure * macro_trend
    # Apply heavy EWMA smoothing to reduce signal turnover (halflife 60)
    # This addresses the high turnover regularizer identified in parent analysis
    return EMA(raw_signal, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.2600 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.1618 | она же до штрафа за оборот |
| `rank_ic` | +0.0150 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5081 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2079 | RankICIR на окне допуска |
| `sharpe_val` | +0.4981 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6334 | Calmar там же |
| `mdd_val` | +0.3790 | максимальная просадка там же |
| `b2_sharpe` | +0.3406 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0547 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0860 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.2796 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9785 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fcb9c4cf`; explore=`baf48999`; inspirations=`8253c0c7`, `ec3b8894`

## Why this mutation
This factor combines macro-conditioned price-volume interaction with liquidity-based microstructure frictions to move beyond simple momentum/reversal clones. By using long-window (60-day) smoothing and normalizing price-VWAP deviations against macro trends, we aim to reduce turnover and increase signal persistence.

## Insights used
- [strategy_mutation][beneficial][high]: Factor signal_turnover_ann is 83.3, causing a turnover_reg of 0.208, which significantly hurts the fitness score. Implement smoothing (e.g., EMA) on the output factor to decrease signal turnover.
- [strategy_mutation][fragile][medium]: The 10-bar window for TS_CORR is too short and noisy. Increase the look-back window to 60 or 120 bars to capture more stable, regime-dependent relationships instead of short-term noise.
- [mechanism_expansion][fragile][medium]: The factor relies solely on close price returns. Incorporate 'turnover' or 'vwap' to capture microstructure frictions, as current style_max_corr (0.868) suggests it is a momentum/reversal clone.

## Concrete changes from the parent
1. **Implemented a 60-bar EWMA-smoothed price-VWAP deviation factor modulated by macro-trend interaction.** — Replacing short-term price-volume correlations with price-VWAP deviations (liquidity pressure) significantly reduces noise. EWMA smoothing at 60 bars stabilizes the signal, reducing turnover costs and improving the signal-to-noise ratio in line with the identified fragmentation of standard momentum/reversal styles.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `83e13785` | 2 | evolved | -2.2600 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fcb9c4cf.py
+++ child/83e13785.py
@@ -1,14 +1,21 @@
-"""Alpha158 CORD10: correlation of the price ratio with the log volume ratio over 10 bars. qlib Alpha158DL.get_feature_config() feature; change-vs-change price-volume link. Data: close, volume."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_CORR, LOG, SHIFT
-
+from helper import EMA, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")   # цены закрытия
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    pr = c / SHIFT(c, 1)                # дневное отношение цен
-    vr = LOG(v / SHIFT(v, 1) + 1)       # лог-отношение объёмов
-    return TS_CORR(pr, vr, 10)  # итоговый признак Alpha158 (wide begin x secid)+    # Extract primary liquidity and price data
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    # Macro context to provide non-momentum signal source
+    usdrub = panel['usdrub'].unstack('secid')
+    # Calculate liquidity-based price pressure: deviation from VWAP
+    # High relative price to VWAP indicates excess demand or liquidity exhaustion
+    pressure = (c - v) / c
+    # Integrate macro-trend to modulate the factor signal
+    # Using 60-day trend of USDRUB to condition the pressure signal
+    macro_trend = usdrub / SHIFT(usdrub, 60)
+    # Combine pressure with macro context
+    raw_signal = pressure * macro_trend
+    # Apply heavy EWMA smoothing to reduce signal turnover (halflife 60)
+    # This addresses the high turnover regularizer identified in parent analysis
+    return EMA(raw_signal, 60)
```

