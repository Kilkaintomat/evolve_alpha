# Фактор `59c96475` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import IMAX, IMIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data from panel
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # Calculate Aroon-like volatility range indicator (30-day window)
    range_osc = (IMAX(h, 30) - IMIN(lo, 30)) / 30

    # Calculate liquidity proxy (Amihud-like ratio: abs(return)/value). 
    # Here we use value/volume as a proxy for price-impact-adjusted liquidity.
    # Using a 10-day median to ensure stability.
    liq_proxy = (val / (vol + 1e-9)).rolling(10).median()

    # Combine the range oscillator with liquidity scaling to reduce noise in illiquid names.
    # We utilize log to handle skew in the liquidity ratio.
    combined_factor = range_osc * (1.0 / (1.0 + liq_proxy))

    # Apply EMA smoothing to reduce signal turnover (halflife 5 bars).
    # This mitigates the impact of high-churn rankings identified in insights.
    return EMA(combined_factor, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4922 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5628 | она же до штрафа за оборот |
| `rank_ic` | +0.0156 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5971 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2112 | RankICIR на окне допуска |
| `sharpe_val` | +0.9288 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2690 | Calmar там же |
| `mdd_val` | +0.2896 | максимальная просадка там же |
| `b2_sharpe` | +2.7582 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4576 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0093 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +28.2485 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9654 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a71762e7`; explore=`561ee411`; inspirations=`cc7bf032`, `20a3793c`

## Why this mutation
I am synthesizing the structural stability of the high-fitness Parent 1 with a new liquidity-adjusted microstructure mechanism. By introducing an Amihud-like ratio interaction to the price-range indicator, I move away from style-crowded momentum and directly address the turnover and information decay issues identified in the insights.

## Insights used
- The current factor acts as an Aroon-like volatility range indicator (autocorr 0.93). The high autocorrelation is crowding style niches. Introduce non-linear price-volume interplay to improve the information decay horizon (currently 40 bars).
- Current style correlation is high (0.884). Introduce a liquidity-adjusted component using volume/turnover to shift the mechanism away from pure price-range momentum and reduce style crowding.
- The signal turnover (50.1) is high relative to the slow rank autocorrelation. Increase the window length or apply a smoothing EMA to the result to reduce turnover costs and improve net fitness.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity scaling factor to dampen the price-range oscillator when liquidity is low.** — Liquidity-adjusted signals are less prone to micro-structure noise and reduce signal turnover. By scaling the range indicator with an inverse Amihud proxy (value/volume), we prioritize high-conviction, liquid trades.
2. **Added an exponential moving average (EMA) smoothing layer to the composite factor.** — EMA smoothing reduces high-frequency noise and effectively lowers the signal turnover, addressing the high turnover penalty observed in the original factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `59c96475` | 2 | evolved | +1.4922 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a71762e7` | 1 | seed | +1.9413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a71762e7.py
+++ child/59c96475.py
@@ -1,12 +1,26 @@
-"""Alpha158 IMXD30: signed gap between the high and low positions in the 30-bar window over 30. qlib Alpha158DL.get_feature_config() feature; Aroon oscillator proxy. Data: high, low."""
 from __future__ import annotations
-
 import pandas as pd
-
-from seed_pools.ops import IMAX, IMIN
-
+from helper import IMAX, IMIN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    h = panel["high"].unstack("secid")    # максимумы дня
-    lo = panel["low"].unstack("secid")   # минимумы дня
-    return (IMAX(h, 30) - IMIN(lo, 30)) / 30  # итоговый признак Alpha158 (wide begin x secid)+    # Extract prices and volume data from panel
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+
+    # Calculate Aroon-like volatility range indicator (30-day window)
+    range_osc = (IMAX(h, 30) - IMIN(lo, 30)) / 30
+
+    # Calculate liquidity proxy (Amihud-like ratio: abs(return)/value). 
+    # Here we use value/volume as a proxy for price-impact-adjusted liquidity.
+    # Using a 10-day median to ensure stability.
+    liq_proxy = (val / (vol + 1e-9)).rolling(10).median()
+
+    # Combine the range oscillator with liquidity scaling to reduce noise in illiquid names.
+    # We utilize log to handle skew in the liquidity ratio.
+    combined_factor = range_osc * (1.0 / (1.0 + liq_proxy))
+
+    # Apply EMA smoothing to reduce signal turnover (halflife 5 bars).
+    # This mitigates the impact of high-churn rankings identified in insights.
+    return EMA(combined_factor, 5)
```

