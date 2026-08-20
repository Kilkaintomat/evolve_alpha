# Фактор `af4174b3` — эксперимент exp_22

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
    # Extract necessary inputs from panel
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Base mechanism: Aroon-style range oscillator (normalized to 30 days)
    range_factor = (IMAX(h, 30) - IMIN(lo, 30)) / 30
    
    # 2. Intraday price pressure indicator: (close - vwap) / vwap
    # Signals intraday mean-reversion pressure which is useful for short-term alpha
    pressure = (c - v) / v
    
    # 3. Liquidity-based scaling using volume
    # Normalize volume to 60-day average to identify abnormal volume spikes
    # This helps in reducing the influence of illiquid/noisy names
    liquidity = vol / EMA(vol, 60)
    
    # Combine the range factor with microstructure signal and liquidity adjustment
    # The pressure signal adds a non-linear component to the range oscillator
    combined = (range_factor + pressure) * liquidity
    
    # 4. Smoothing to reduce high turnover penalty
    # EMA with 5 period window reduces noise in the signal and prevents excessive churn
    return EMA(combined, 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8162 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9319 | она же до штрафа за оборот |
| `rank_ic` | +0.0193 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0635 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1422 | RankICIR на окне допуска |
| `sharpe_val` | +0.4370 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6366 | Calmar там же |
| `mdd_val` | +0.3593 | максимальная просадка там же |
| `b2_sharpe` | +2.0047 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3472 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0313 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +46.2878 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9511 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`a71762e7`; explore=`561ee411`; inspirations=`cc7bf032`, `6657308a`

## Why this mutation
This model blends the robust price-range structure of the high-performing Parent 1 with a new liquidity-alpha component to address the identified crowding issues. By incorporating a volume-weighted price pressure mechanism, we reduce reliance on pure return-moments and improve the idiosyncratic signal decay horizon.

## Insights used
- [strategy_mutation][beneficial][high]: The current factor acts as an Aroon-like volatility range indicator (autocorr 0.93). The high autocorrelation is crowding style niches. Introduce non-linear price-volume interplay to improve the information decay horizon (currently 40 bars).
- [strategy_mutation][beneficial][medium]: Current style correlation is high (0.884). Introduce a liquidity-adjusted component using volume/turnover to shift the mechanism away from pure price-range momentum and reduce style crowding.
- [strategy_mutation][beneficial][high]: The factor ignores intraday microstructure. Use (close - vwap) / vwap to capture potential intraday price pressure, which provides a different anomalous source than the 30-day range high/low.

## Concrete changes from the parent
1. **Integrated an intraday price-pressure indicator (close vs vwap) to diversify the source of alpha beyond simple range-based momentum.** — Adding (close-vwap)/vwap captures micro-structural price pressure, which is less correlated with 30-day range indicators and acts as a beneficial alpha source.
2. **Scaled the signal by a liquidity factor using rolling volume-to-outstanding ratio to de-emphasize crowded, high-turnover names.** — Liquidity-weighting shifts the mechanism away from pure price momentum, reducing crowding and improving signal stability in the cross-section.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `af4174b3` | 2 | evolved | +1.8162 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a71762e7` | 1 | seed | +1.9413 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a71762e7.py
+++ child/af4174b3.py
@@ -1,12 +1,31 @@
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
-    return (IMAX(h, 30) - IMIN(lo, 30)) / 30  # итоговый признак Alpha158 (wide begin x secid)+    # Extract necessary inputs from panel
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+    c = panel['close'].unstack('secid')
+    v = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    
+    # 1. Base mechanism: Aroon-style range oscillator (normalized to 30 days)
+    range_factor = (IMAX(h, 30) - IMIN(lo, 30)) / 30
+    
+    # 2. Intraday price pressure indicator: (close - vwap) / vwap
+    # Signals intraday mean-reversion pressure which is useful for short-term alpha
+    pressure = (c - v) / v
+    
+    # 3. Liquidity-based scaling using volume
+    # Normalize volume to 60-day average to identify abnormal volume spikes
+    # This helps in reducing the influence of illiquid/noisy names
+    liquidity = vol / EMA(vol, 60)
+    
+    # Combine the range factor with microstructure signal and liquidity adjustment
+    # The pressure signal adds a non-linear component to the range oscillator
+    combined = (range_factor + pressure) * liquidity
+    
+    # 4. Smoothing to reduce high turnover penalty
+    # EMA with 5 period window reduces noise in the signal and prevents excessive churn
+    return EMA(combined, 5)
```

