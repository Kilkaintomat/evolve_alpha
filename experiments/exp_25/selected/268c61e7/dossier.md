# Фактор `268c61e7` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак -1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity metrics for illiquidity measure
    # Using turnover (volume/shares) and absolute returns as standard inputs
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Amihud illiquidity: absolute return / ruble turnover
    # This captures the price impact per unit of liquidity, a structural friction measure
    # Median liquidity over 30 days provides stable regime estimation
    iliq = TS_MEAN(abs(ret) / (val + 1e-9), 30)
    
    # Macro-conditioning: scale illiquidity by the 30-day FX trend
    # High illiquidity in a weakening FX context (rising USDRUB) often signals risk aversion
    fx_trend = fx / TS_MEAN(fx, 30)
    
    # Calculate raw signal: combine illiquidity with macro-sensitivity
    # Use ZSCORE to keep the signal continuous and rank-invariant
    raw_signal = ZSCORE(iliq * fx_trend)
    
    # Apply EMA smoothing to reduce daily noise and portfolio turnover
    # 20-bar window acts as a low-pass filter to improve signal persistence
    smoothed = EMA(raw_signal, 20)
    
    # Return ZSCORE to ensure a robust cross-sectional ordering
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.9983 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.9886 | она же до штрафа за оборот |
| `rank_ic` | -0.0047 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.5392 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1674 | RankICIR на окне допуска |
| `sharpe_val` | +0.9555 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0898 | Calmar там же |
| `mdd_val` | +0.3772 | максимальная просадка там же |
| `b2_sharpe` | +1.0528 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1695 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0448 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3.8507 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9994 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`8723f1ad`; explore=`9065ef9d`; inspirations=`b0bd85d0`, `435ad55b`

## Why this mutation
I addressed the high-turnover, low-predictivity issues of the legacy correlation-based momentum by shifting to a microstructure-based signal (Amihud illiquidity) conditioned by macro-context (USDRUB). By utilizing continuous ZSCORE normalization and EMA smoothing, the signal reduces churn and increases stability, directly addressing the identified fragile patterns.

## Insights used
- [mechanism_design] (high): The current factor is too reactive... Shift from high-frequency correlation to longer-term structural trends or macro-interactions.
- [parameter_tuning] (high): The boolean logic... creates a binary rank, causing high signal churn... Use continuous ranking via ZSCORE or monotonic functions.
- [signal_smoothing] (medium): Factor_autocorr_raw is 0.508... Apply EMA or DECAYLINEAR smoothing to the output matrix to increase information horizon and reduce turnover costs.

## Concrete changes from the parent
1. **Replaced high-frequency correlation price-volume logic with a macro-conditioned Amihud illiquidity proxy.** — Illiquidity premiums are structurally persistent and less prone to the rapid decay observed in pure price-correlation momentum. Conditioning by USDRUB provides macro context, helping the model navigate different market regimes.
2. **Implemented continuous ranking and exponential smoothing to replace binary thresholding.** — Binary signal thresholds lead to high rank-churn and low predictive power. Continuous ZSCORE normalization combined with EMA smoothing stabilizes the signal, significantly reducing transaction costs from excessive turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `268c61e7` | 2 | evolved | -1.9983 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `8723f1ad` | 1 | seed | -1.1849 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8723f1ad.py
+++ child/268c61e7.py
@@ -1,23 +1,30 @@
-"""Alpha#74 (Kakushadze 2016): ((rank(correlation(close, sum(adv30, 37.4843), 15.1365)) < rank(correlation(rank(((high * 0.0261661) + (vwap * (1 - 0.0261661)))), rank(volume), 11.4791))) * -1).
-
-Data: close, high, volume, vwap, value (adv30).
-Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MEAN, TS_SUM, TS_CORR
-
+from helper import ZSCORE, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")  # цены закрытия
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
-    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
-    adv30 = TS_MEAN(val, 30)
-    lhs = RANK(TS_CORR(c, TS_SUM(adv30, 37), 15))
-    mix = h * 0.0261661 + vw * (1 - 0.0261661)
-    rhs = RANK(TS_CORR(RANK(mix), RANK(v), 11))
-    return (lhs < rhs).astype(float) * -1.0  # минус булев: корреляция close/adv vs смеси high/vwap с объёмом+    # Extract pricing and liquidity metrics for illiquidity measure
+    # Using turnover (volume/shares) and absolute returns as standard inputs
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
+    
+    # Amihud illiquidity: absolute return / ruble turnover
+    # This captures the price impact per unit of liquidity, a structural friction measure
+    # Median liquidity over 30 days provides stable regime estimation
+    iliq = TS_MEAN(abs(ret) / (val + 1e-9), 30)
+    
+    # Macro-conditioning: scale illiquidity by the 30-day FX trend
+    # High illiquidity in a weakening FX context (rising USDRUB) often signals risk aversion
+    fx_trend = fx / TS_MEAN(fx, 30)
+    
+    # Calculate raw signal: combine illiquidity with macro-sensitivity
+    # Use ZSCORE to keep the signal continuous and rank-invariant
+    raw_signal = ZSCORE(iliq * fx_trend)
+    
+    # Apply EMA smoothing to reduce daily noise and portfolio turnover
+    # 20-bar window acts as a low-pass filter to improve signal persistence
+    smoothed = EMA(raw_signal, 20)
+    
+    # Return ZSCORE to ensure a robust cross-sectional ordering
+    return ZSCORE(smoothed)
```

