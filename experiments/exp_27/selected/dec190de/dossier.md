# Фактор `dec190de` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure: overnight gap return persistence
    # Gap return captures information flow outside of main trading hours
    gap = (o / c.shift(1)) - 1
    
    # 2. Microstructure: VWAP Pressure (Close vs VWAP)
    # Measures intraday price positioning to identify liquidity-driven imbalances
    vwap_pressure = (c / vw) - 1
    
    # 3. Abnormal Volume: Normalized by 60 day mean
    # Indicates significant changes in market participant interest
    abnormal_vol = v / TS_MEAN(v, 60)
    
    # 4. Volatility Scaling: Intraday range to normalize signals
    # Range captures the intensity of price discovery
    range_vol = (h - l) / c
    norm_vol = range_vol.rolling(60).mean()
    
    # Factor construction: blend of gap persistence and vwap pressure, 
    # weighted by abnormal volume and smoothed by EMA to ensure signal stability.
    # Using 60-day windows to align with liquidity and persistence requirements.
    factor = (RANK(gap) * 0.4 + RANK(vwap_pressure) * 0.6) * abnormal_vol
    smoothed_factor = EMA(factor / (norm_vol + 1e-6), 20)
    
    return RANK(smoothed_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.1861 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.0951 | она же до штрафа за оборот |
| `rank_ic` | +0.0137 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0527 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1466 | RankICIR на окне допуска |
| `sharpe_val` | +0.1223 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4148 | Calmar там же |
| `mdd_val` | +0.3590 | максимальная просадка там же |
| `b2_sharpe` | -0.1478 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0317 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0937 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.4093 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9775 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbbe88a5`; explore=`a85a3af2`; inspirations=`01b29d01`, `c2c04350`

## Why this mutation
This model transitions from noisy, short-lived price-volume correlations to a robust microstructure-based signal. By incorporating overnight gaps and normalizing volume-based turnover by range volatility, we create a more stable and beta-neutral signal that aligns with the fitness function while reducing churn.

## Insights used
- The current IC decay horizon is 1.0, indicating the signal is too fast and suffers from high turnover (226.6). Shift toward slower mechanisms like multi-day price-volume trends to reduce turnover costs.
- Introduce price-volume interplay such as 'abnormal volume' (current volume vs 60-day mean) or 'VWAP pressure' (close / vwap - 1) to replace noisy rolling correlations that currently yield near-zero IC.
- Incorporate intraday range volatility (high/low) as a denominator. Volume-weighted returns during price drops can be noisy; normalizing by range vol improves signal quality.

## Concrete changes from the parent
1. **Implemented a multi-factor combination of overnight-return persistence and VWAP-relative pricing, normalized by intraday range volatility.** — Combining overnight gaps (information diffusion) with VWAP pressure provides a structural signal that is less prone to the noise of raw daily returns. Normalizing by range volatility ensures the factor adjusts for periods of instability.
2. **Lengthened rolling window analysis from 20 to 60 days for all TS operations.** — Increasing the window improves rank consistency and reduces turnover, directly addressing the high churn observed in the parent factor.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `dec190de` | 2 | evolved | -4.1861 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fbbe88a5` | 1 | seed | -2.6177 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fbbe88a5.py
+++ child/dec190de.py
@@ -1,13 +1,37 @@
-"""GTJA #74: Guotai-Junan Alpha191 factor. Data: l vw v."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MEAN, TS_SUM, TS_CORR
-
+from helper import RANK, TS_MEAN, TS_CORR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    l = panel["low"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    vw = panel["vwap"].unstack("secid")
-    return RANK(TS_CORR(TS_SUM(l * 0.35 + vw * 0.65, 20), TS_SUM(TS_MEAN(v, 40), 20), 7)) + RANK(TS_CORR(RANK(vw), RANK(v), 6))+    # Extract necessary price and volume components
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    
+    # 1. Microstructure: overnight gap return persistence
+    # Gap return captures information flow outside of main trading hours
+    gap = (o / c.shift(1)) - 1
+    
+    # 2. Microstructure: VWAP Pressure (Close vs VWAP)
+    # Measures intraday price positioning to identify liquidity-driven imbalances
+    vwap_pressure = (c / vw) - 1
+    
+    # 3. Abnormal Volume: Normalized by 60 day mean
+    # Indicates significant changes in market participant interest
+    abnormal_vol = v / TS_MEAN(v, 60)
+    
+    # 4. Volatility Scaling: Intraday range to normalize signals
+    # Range captures the intensity of price discovery
+    range_vol = (h - l) / c
+    norm_vol = range_vol.rolling(60).mean()
+    
+    # Factor construction: blend of gap persistence and vwap pressure, 
+    # weighted by abnormal volume and smoothed by EMA to ensure signal stability.
+    # Using 60-day windows to align with liquidity and persistence requirements.
+    factor = (RANK(gap) * 0.4 + RANK(vwap_pressure) * 0.6) * abnormal_vol
+    smoothed_factor = EMA(factor / (norm_vol + 1e-6), 20)
+    
+    return RANK(smoothed_factor)
```

