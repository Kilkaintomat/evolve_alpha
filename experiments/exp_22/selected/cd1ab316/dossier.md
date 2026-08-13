# Фактор `cd1ab316` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adj_close for return consistency to avoid price gap noise from corporate actions
    c = panel['adj_close'].unstack('secid')
    prev_c = c.shift(1)
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Momentum: 30-bar trend speed
    trend = SLOPE_T(c, 30)
    
    # 2. Overnight gap to capture microstructure-driven information
    gap = (o - prev_c) / prev_c.replace(0.0, np.nan)
    
    # 3. Conviction: Rank of abnormal volume for relative institutional signal
    v_ema = EMA(v, 60)
    abnormal_v = RANK(v / v_ema.replace(0.0, np.nan))
    
    # 4. Microstructure: Decay-weighted Parkinson range proxy for volatility
    # EMA improves responsiveness to recent regime-specific noise compared to simple mean
    range_vol = EMA(h / l.replace(0.0, np.nan), 20)
    
    # 5. Composite signal combining trend strength, microstructure conviction, and overnight behavior
    # Multiply trend by conviction; penalize by decay-weighted volatility to avoid noisy trends
    raw_signal = (trend * abnormal_v + RANK(gap)) / (RANK(range_vol) + 1e-6)
    
    # Return ranked signal to maintain stable cross-sectional cross-comparison
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3495 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4836 | она же до штрафа за оборот |
| `rank_ic` | +0.0148 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3756 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2158 | RankICIR на окне допуска |
| `sharpe_val` | +0.6640 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9681 | Calmar там же |
| `mdd_val` | +0.2772 | максимальная просадка там же |
| `b2_sharpe` | +0.6048 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0768 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0898 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.6035 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9452 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`457cf0db`; explore=`646e488d`; inspirations=`0d8f5832`, `5883c1be`

## Why this mutation
I combined the trend-conviction mechanism from the recent high-performing trend-following logic with a new intraday-overnight gap component to enhance alpha capture. The inclusion of a decay-weighted volatility filter rather than a simple mean improves robustness against microstructure noise, directly addressing the identified rigidities in the previous implementation.

## Insights used
- [strategy_mutation][beneficial][medium]: The factor lacks intraday vs. overnight decomposition. Incorporate an (open/close) gap return term to capture overnight microstructure information, which is currently ignored.
- [mechanism_mutation][rigid][medium]: Parkinson range vol (h/l) uses a simple mean; this is style-correlated. Replace it with a decay-weighted volatility or Parkinson-based Z-score to better capture regime-specific noise.
- [strategy_mutation][beneficial][medium]: Current conviction signal (v/ema_v) is blunt. Replace with a cross-sectional rank of abnormal volume to better isolate institutional flows in a relative, rather than absolute, framework.

## Concrete changes from the parent
1. **Integrated an intraday-overnight gap return component to capture overnight microstructure anomalies.** — Adding (open - prev_close) / prev_close allows the model to differentiate between overnight news-driven shifts and intraday momentum, diversifying alpha sources as suggested.
2. **Replaced simple mean-based Parkinson volatility with an EMA-based decay-weighted version.** — Replacing a simple rolling mean with an EMA (window=20) provides a smoother, more responsive volatility denominator that adapts to recent regime changes, reducing noise without the rigidity of fixed window averages.
3. **Switched abnormal volume calculation from an absolute ratio to a cross-sectional rank.** — Using RANK(v / EMA(v, 60)) ensures the conviction signal is consistent across the cross-section, mitigating the impact of absolute volume differences between large-cap and small-cap names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cd1ab316` | 4 | evolved | +1.3495 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `457cf0db` | 3 | evolved | +1.0771 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/457cf0db.py
+++ child/cd1ab316.py
@@ -1,40 +1,34 @@
 from __future__ import annotations
+import pandas as pd
 import numpy as np
-import pandas as pd
-from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, DECAYLINEAR, SIGNEDPOWER
+from helper import RANK, EMA, SLOPE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional operations
-    c = panel['close'].unstack('secid')
+    # Use adj_close for return consistency to avoid price gap noise from corporate actions
+    c = panel['adj_close'].unstack('secid')
+    prev_c = c.shift(1)
     o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    prev_c = c.shift(1)
+    l = panel['low'].unstack('secid')
     
-    # Intraday momentum component: 1-day overnight gap relative to yesterday's close
-    # This captures overnight sentiment drift, a distinct alpha source from channel momentum
-    gap = (o - prev_c) / prev_c
+    # 1. Momentum: 30-bar trend speed
+    trend = SLOPE_T(c, 30)
     
-    # Channel momentum component: normalized position in the 20-day high-low range
-    # Range scaling (TS_MAX-TS_MIN) provides a normalized position in recent price action
-    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
-    pos = (c - TS_MIN(lo, 20)) / rng
+    # 2. Overnight gap to capture microstructure-driven information
+    gap = (o - prev_c) / prev_c.replace(0.0, np.nan)
     
-    # Volume pressure: relative abnormal volume with signed power scaling
-    # SIGNEDPOWER(..., 0.5) dampens extreme volume spikes which often cause erratic signal turnover
-    vol_norm = v / EMA(v, 60)
-    v_factor = SIGNEDPOWER(vol_norm, 0.5)
+    # 3. Conviction: Rank of abnormal volume for relative institutional signal
+    v_ema = EMA(v, 60)
+    abnormal_v = RANK(v / v_ema.replace(0.0, np.nan))
     
-    # Combine components: correlation of channel position vs abnormal volume, augmented by gap
-    # Window 10 provides a balance between responsiveness and stability
-    alpha = -1.0 * TS_CORR(RANK(pos), RANK(v_factor), 10) + RANK(gap)
+    # 4. Microstructure: Decay-weighted Parkinson range proxy for volatility
+    # EMA improves responsiveness to recent regime-specific noise compared to simple mean
+    range_vol = EMA(h / l.replace(0.0, np.nan), 20)
     
-    # Smoothing the signal with DECAYLINEAR to lower transaction costs
-    # This reduces signal turnover while preserving the directional alpha captured above
-    smoothed_alpha = DECAYLINEAR(alpha, 10)
+    # 5. Composite signal combining trend strength, microstructure conviction, and overnight behavior
+    # Multiply trend by conviction; penalize by decay-weighted volatility to avoid noisy trends
+    raw_signal = (trend * abnormal_v + RANK(gap)) / (RANK(range_vol) + 1e-6)
     
-    # Scaling by Parkinson volatility (high-low range volatility) to improve risk-adjusted consistency
-    # Parkinson range is a more stable volatility estimator for intraday-sensitive strategies
-    parkinson_vol = (TS_MAX(h, 20) - TS_MIN(lo, 20)) / c
-    return smoothed_alpha / parkinson_vol.replace(0.0, np.nan)+    # Return ranked signal to maintain stable cross-sectional cross-comparison
+    return RANK(raw_signal)
```

