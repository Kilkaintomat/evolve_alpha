# Фактор `a666c137` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак -1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_close = close.shift(1)
    
    # 1. Overnight Gap signal: Capture overnight information with non-linear tail amplification
    # Use SIGNEDPOWER to emphasize significant gaps; apply moderate 20-bar decay
    gap = (open_p - prev_close) / (prev_close + 1e-9)
    gap_signal = DECAYLINEAR(SIGNEDPOWER(RANK(gap), 2.0), 20)
    
    # 2. Abnormal Volume: Normalized liquidity filter ensures signal quality
    # Median or mean-based filtering helps reduce impact of spike-related turnover noise
    abn_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
    
    # 3. Execution pressure from VWAP-close divergence
    # Use 60-day decay to enforce persistence and reduce daily turnover churn
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    pressure_signal = DECAYLINEAR(RANK(vwap_pressure), 60)
    
    # 4. Integrate components for reversal exploitation
    # Subtract pressure from gap to identify recovery potential, conditioned by relative volume
    raw_factor = (gap_signal - pressure_signal) * RANK(abn_vol)
    
    # 5. Final cross-sectional ranking provides a stable long-only signal
    # RANK ensures the output is well-distributed and suitable for the 10-stock book
    return RANK(raw_factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2432 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.0727 | она же до штрафа за оборот |
| `rank_ic` | -0.0105 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.1779 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1458 | RankICIR на окне допуска |
| `sharpe_val` | +0.5922 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7875 | Calmar там же |
| `mdd_val` | +0.3694 | максимальная просадка там же |
| `b2_sharpe` | +0.5032 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0753 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0247 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +126.3675 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8062 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`29172755`; explore=`df9d7a7d`; inspirations=`3adc06e7`, `7d5947c2`

## Why this mutation
Acting on insights regarding high signal turnover and poor rank stability, this mutation replaces the high-frequency ZSCORE approach with a more robust, decay-smoothed Price-VWAP divergence mechanism. By decoupling signal components and using longer 60-day decay windows, we force the ranking to be more persistent, directly addressing the turnover regularizer penalty while maintaining the microstructure friction discovery mechanism.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_regularization][rigid][high]
- [mechanism_expansion][fragile][medium]

## Concrete changes from the parent
1. **Implemented a 60-day decay-weighted Price-VWAP divergence signal.** — Replacing ZSCORE with a 60-day DECAYLINEAR smoothed divergence forces the signal to capture persistent microstructure pressure rather than daily noise, reducing turnover and improving signal autocorrelation.
2. **Decoupled overnight gap reversal and intraday pressure components with distinct decay scales.** — By applying different decay horizons to the gap and pressure components, we balance the immediate reaction to overnight news with the persistent intraday liquidity drift, preventing a single noisy component from dominating the turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a666c137` | 9 | evolved | -0.2432 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `29172755` | 1 | seed | -0.6621 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/29172755.py
+++ child/a666c137.py
@@ -1,23 +1,33 @@
-"""Alpha#88 (Kakushadze 2016): min(rank(decay_linear(((rank(open) + rank(low)) - (rank(high) + rank(close))), 8.06882)), Ts_Rank(decay_linear(correlation(Ts_Rank(close, 8.44728), Ts_Rank(adv60, 20.6966), 8.01266), 6.65053), 2.61957)).
-
-Data: open, close, high, low, value (adv60).
-Source: arXiv:1601.00991 Appendix A. adv{d} = TS_MEAN(value, d).
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MEAN, TS_RANK, DECAYLINEAR, TS_CORR
-from seed_pools.ops import LESS
-
+from helper import RANK, DECAYLINEAR, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    o = panel["open"].unstack("secid")  # цены открытия
-    c = panel["close"].unstack("secid")  # цены закрытия
-    h = panel["high"].unstack("secid")  # внутридневные максимумы
-    lo = panel["low"].unstack("secid")  # внутридневные минимумы
-    val = panel["value"].unstack("secid")  # рублёвый оборот дня (база для adv)
-    adv60 = TS_MEAN(val, 60)
-    a = RANK(DECAYLINEAR((RANK(o) + RANK(lo)) - (RANK(h) + RANK(c)), 8))
-    b = TS_RANK(DECAYLINEAR(TS_CORR(TS_RANK(c, 8), TS_RANK(adv60, 20), 8), 6), 2)
-    return LESS(a, b)  # минимум сглаженной структуры OHLC-рангов и корреляции close/adv+    # Extract pricing components for microstructure analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    prev_close = close.shift(1)
+    
+    # 1. Overnight Gap signal: Capture overnight information with non-linear tail amplification
+    # Use SIGNEDPOWER to emphasize significant gaps; apply moderate 20-bar decay
+    gap = (open_p - prev_close) / (prev_close + 1e-9)
+    gap_signal = DECAYLINEAR(SIGNEDPOWER(RANK(gap), 2.0), 20)
+    
+    # 2. Abnormal Volume: Normalized liquidity filter ensures signal quality
+    # Median or mean-based filtering helps reduce impact of spike-related turnover noise
+    abn_vol = volume / (TS_MEAN(volume, 60) + 1e-9)
+    
+    # 3. Execution pressure from VWAP-close divergence
+    # Use 60-day decay to enforce persistence and reduce daily turnover churn
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
+    pressure_signal = DECAYLINEAR(RANK(vwap_pressure), 60)
+    
+    # 4. Integrate components for reversal exploitation
+    # Subtract pressure from gap to identify recovery potential, conditioned by relative volume
+    raw_factor = (gap_signal - pressure_signal) * RANK(abn_vol)
+    
+    # 5. Final cross-sectional ranking provides a stable long-only signal
+    # RANK ensures the output is well-distributed and suitable for the 10-stock book
+    return RANK(raw_factor)
```

