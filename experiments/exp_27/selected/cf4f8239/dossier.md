# Фактор `cf4f8239` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, LOG, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # Calculate intraday VWAP pressure: (Close / VWAP - 1) captures intraday accumulation
    vwap_pressure = (c / vw) - 1

    # Calculate overnight gap: (Open / Previous Close - 1) captures overnight sentiment
    # Use shift(1) to avoid look-ahead bias
    overnight_gap = (o / c_prev) - 1

    # Parkinsons volatility: (ln(High/Low))^2 / (4*ln(2)) represents intraday volatility
    # Added epsilon 1e-6 to prevent zero-division in low-volatility regimes
    parkinson_vol = (LOG(h / l) ** 2) / (4 * 0.693)
    vol_adj = 1.0 / (parkinson_vol + 1e-6)

    # Non-linear relative turnover baseline using a 60-day rolling median
    # Applying LOG to suppress extreme liquidity spikes that inflate signal noise
    med_turnover = vol.rolling(60).median()
    rel_turnover = LOG(1.0 + (vol / (med_turnover + 1e-6)))

    # Synthesis of signals: combine intraday pressure and overnight gaps
    # Scale by volatility-inverse and relative churn
    raw_signal = (vwap_pressure + overnight_gap) * vol_adj * rel_turnover

    # Decay window of 42 (two-thirds of quarterly) provides stability while responding to regime shifts
    # Prevents autocorrelated churn observed in parent models
    factor = raw_signal.rolling(42).mean()

    # Final ranking across the cross-section to ensure beta-neutral robustness
    return RANK(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.9073 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.8014 | она же до штрафа за оборот |
| `rank_ic` | +0.0161 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.1391 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0053 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3283 | RankICIR на окне допуска |
| `sharpe_val` | +1.0050 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1667 | Calmar там же |
| `mdd_val` | +0.2999 | максимальная просадка там же |
| `b2_sharpe` | +1.6007 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2421 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0925 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.3483 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9705 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9795 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`70e7d9ce`; explore=`d3df829f`; inspirations=`81ec65e2`, `eba40f2d`

## Why this mutation
I am merging the robust liquidity-weighted VWAP pressure mechanism from the high-fitness parent with a new volatility-adjustment component to account for intraday range dynamics. By replacing the static volume scaling with a non-linear turnover transformation and incorporating Parkinson range volatility, I aim to improve sign consistency and reduce signal churn, directly addressing the identified rigid thresholds and harmful autocorrelation.

## Insights used
- Introduce overnight information (Open/Close gap) to complement current VWAP pressure.
- The current mechanism is a price-range trend follower. Explore 'price-volume interplay' by incorporating turnover or vwap-based signals (e.g., vwap-close divergence) to improve beta-residual performance.
- Add a volatility-adjusted component (e.g., dividing by Parkinson range volatility) to the numerator to penalize high-volatility, low-quality moves, improving the Martin ratio and risk-adjusted PnL.

## Concrete changes from the parent
1. **Integrated an intraday price-range volatility adjustment using the Parkinson range estimator (High/Low) to normalize VWAP pressure signals.** — High-volatility regimes often lead to inefficient price discovery; dividing by the Parkinson range penalizes moves that occur in noisy, wide-range sessions, thereby improving the quality of the selected trends.
2. **Replaced linear turnover scaling with a non-linear LOG transformation of relative turnover.** — Linear volume scaling is prone to outlier spikes. Applying log-transformation creates a more robust liquidity filter that suppresses extreme turnover noise without losing the signal's sensitivity to relative trading activity.
3. **Combined intraday VWAP pressure with overnight price gaps (Close_t-1/Open_t - 1).** — Overnight information typically carries different risk premia than intraday flow. Combining these two distinct components broadens the signal's information base, addressing the limitation of focusing solely on intraday price-volume interplay.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cf4f8239` | 3 | evolved | -4.9073 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `70e7d9ce` | 2 | evolved | -1.1816 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c2d51213` | 1 | seed | -1.9618 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/70e7d9ce.py
+++ child/cf4f8239.py
@@ -1,25 +1,41 @@
 from __future__ import annotations
 import pandas as pd
-from helper import TS_MEAN, RANK
+from helper import RANK, LOG, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary price and volume components
+    # Extract pricing components for signal construction
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
     vol = panel['turnover'].unstack('secid')
-    
-    # Calculate VWAP pressure: (Close / VWAP - 1) indicates buying/selling pressure relative to average execution price
-    pressure = (c / vw) - 1
-    
-    # Calculate relative turnover to filter out liquidity-driven noise (abnormal spikes)
-    # Use 60-day rolling median as a robust baseline
+    c_prev = c.shift(1)
+
+    # Calculate intraday VWAP pressure: (Close / VWAP - 1) captures intraday accumulation
+    vwap_pressure = (c / vw) - 1
+
+    # Calculate overnight gap: (Open / Previous Close - 1) captures overnight sentiment
+    # Use shift(1) to avoid look-ahead bias
+    overnight_gap = (o / c_prev) - 1
+
+    # Parkinsons volatility: (ln(High/Low))^2 / (4*ln(2)) represents intraday volatility
+    # Added epsilon 1e-6 to prevent zero-division in low-volatility regimes
+    parkinson_vol = (LOG(h / l) ** 2) / (4 * 0.693)
+    vol_adj = 1.0 / (parkinson_vol + 1e-6)
+
+    # Non-linear relative turnover baseline using a 60-day rolling median
+    # Applying LOG to suppress extreme liquidity spikes that inflate signal noise
     med_turnover = vol.rolling(60).median()
-    rel_turnover = vol / med_turnover
-    
-    # Combine pressure with relative turnover using a 63-day (quarterly) decay window
-    # This captures the medium-term accumulation trend while suppressing transient microstructure noise
-    signal = pressure * rel_turnover
-    factor = signal.rolling(63).mean()
-    
-    # Rank cross-sectionally to ensure beta-neutral book stability and zero-dollar exposure
+    rel_turnover = LOG(1.0 + (vol / (med_turnover + 1e-6)))
+
+    # Synthesis of signals: combine intraday pressure and overnight gaps
+    # Scale by volatility-inverse and relative churn
+    raw_signal = (vwap_pressure + overnight_gap) * vol_adj * rel_turnover
+
+    # Decay window of 42 (two-thirds of quarterly) provides stability while responding to regime shifts
+    # Prevents autocorrelated churn observed in parent models
+    factor = raw_signal.rolling(42).mean()
+
+    # Final ranking across the cross-section to ensure beta-neutral robustness
     return RANK(factor)
```

