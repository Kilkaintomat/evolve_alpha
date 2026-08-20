# Фактор `ca9747c2` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volumes for cross-sectional processing
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = close.pct_change(fill_method=None)

    # Abnormal volume: current volume relative to 60-bar moving average
    # This captures sudden liquidity shocks that often precede reversals
    sma60_vol = SMA_CN(volume, 60, 1)
    abnormal_volume = volume / sma60_vol

    # Price-volume reversal mechanism:
    # Scale abnormal volume by the negation of the return to capture
    # the tendency for high-turnover days to signal exhaustion or overreaction.
    # Using EMA as a decay-weight buffer to reduce signal churn.
    raw_signal = -ret * abnormal_volume
    
    # Apply EMA decay smoothing to reduce signal noise and rank autocorrelation,
    # which makes the ranking more robust against microstructure noise.
    smoothed_signal = EMA(raw_signal, 10)

    # Return the cross-sectional rank of the signal
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -6.2356 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -6.0127 | она же до штрафа за оборот |
| `rank_ic` | +0.0003 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.3398 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1488 | RankICIR на окне допуска |
| `sharpe_val` | -1.0835 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | -0.2498 | Calmar там же |
| `mdd_val` | +0.5551 | максимальная просадка там же |
| `b2_sharpe` | -3.5024 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.4410 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0801 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +89.1489 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8740 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`afa901a8`; explore=`a3c97a5c`; inspirations=`372753ca`, `4a0a303e`

## Why this mutation
I am replacing the saturated GTJA #10 logic with a liquid-market microstructure mechanism that uses return-volume divergence, specifically incorporating a return-weighted abnormal turnover ratio to capture liquidity-driven reversals. This addresses the style-saturation and excessive turnover of the parent by shifting to a more robust, price-volume interplay mechanism while utilizing decay-weighted smoothing to ensure signal persistence.

## Insights used
- Current momentum-volatility blend is style-saturated (style_max_corr=0.451). Replace TS_MAX(TS_STD) logic with price-volume interaction mechanism, such as abnormal volume (volume/SMA(volume, 60)) scaled by return to capture liquidity-based reversals.
- The turnover regularizer is high due to slow churn. Attempt to use decay-weighted moving averages (DECAYLINEAR) instead of TS_MAX to smooth transitions and lower annual turnover costs.
- Exploit price-volume divergence. Use volume-weighted price deviation from VWAP or abnormal turnover ratios instead of raw price-low positions.

## Concrete changes from the parent
1. **Implemented a liquidity-conditioned reversal mechanism using abnormal turnover ratio scaled by the opposite of the return sign.** — Abnormal turnover (current volume relative to its 60-day trend) acting as a proxy for liquidity-driven information shocks allows for better tail discrimination, which directly addresses the low RankIC of the previous model.
2. **Replaced short-window TS_MAX logic with an EMA-based decay smoothing for signal construction.** — DECAYLINEAR or similar smoothing reduces the high signal churn observed in parent 1, thereby lowering the turnover regularizer and improving the long-term consistency of the signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `ca9747c2` | 2 | evolved | -6.2356 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `afa901a8` | 1 | seed | -2.0879 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/afa901a8.py
+++ child/ca9747c2.py
@@ -1,12 +1,27 @@
-"""GTJA #10: Guotai-Junan Alpha191 factor. Data: c ret."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_STD, TS_MAX
-
+from helper import RANK, EMA, SMA_CN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(TS_MAX((c.where(ret >= 0, TS_STD(ret, 20))) ** 2, 5))+    # Extract prices and volumes for cross-sectional processing
+    close = panel['close'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    ret = close.pct_change(fill_method=None)
+
+    # Abnormal volume: current volume relative to 60-bar moving average
+    # This captures sudden liquidity shocks that often precede reversals
+    sma60_vol = SMA_CN(volume, 60, 1)
+    abnormal_volume = volume / sma60_vol
+
+    # Price-volume reversal mechanism:
+    # Scale abnormal volume by the negation of the return to capture
+    # the tendency for high-turnover days to signal exhaustion or overreaction.
+    # Using EMA as a decay-weight buffer to reduce signal churn.
+    raw_signal = -ret * abnormal_volume
+    
+    # Apply EMA decay smoothing to reduce signal noise and rank autocorrelation,
+    # which makes the ranking more robust against microstructure noise.
+    smoothed_signal = EMA(raw_signal, 10)
+
+    # Return the cross-sectional rank of the signal
+    return RANK(smoothed_signal)
```

