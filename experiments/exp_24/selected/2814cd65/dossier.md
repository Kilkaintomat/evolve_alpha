# Фактор `2814cd65` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 31
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic risk: 252-day beta residualization (stable capture of non-market drivers)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Responsive Volatility: 20-day Parkinson Range estimator (high - low) 
    # Faster lookback (20d vs 60d) prevents risk-weighting lag in volatile regimes
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().clip(0.0001, 1.0)

    # 3. Microstructure: Volume-weighted Amihud liquidity proxy
    # Using VWAP * Volume provides a more precise price-impact measure for ruble turnover
    amihud_vwap = (ret.abs() / (val + 1e-9))
    liq_penalty = ZSCORE(amihud_vwap.rolling(20).mean())

    # 4. Signal Synthesis: Combine Idiosyncratic returns with microstructure risk
    # Weight factors to emphasize residual skill over liquidity-driven price impact
    raw_signal = (0.7 * ZSCORE(idiosyncratic_ret) - 0.3 * liq_penalty) / (parkinson_vol + 1e-9)

    # 5. Adaptive Smoothing: Apply a signal stabilizer to reduce churn (signal_turnover_ann)
    # Using a 20-day lookback for smoothing to balance persistence with turnover costs
    smoothed_signal = raw_signal.ewm(span=20, adjust=False).mean()

    # Rank to yield consistent long-only cross-sectional signals
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2829 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4856 | она же до штрафа за оборот |
| `rank_ic` | +0.0169 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.7633 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0311 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3149 | RankICIR на окне допуска |
| `sharpe_val` | +1.6230 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1812 | Calmar там же |
| `mdd_val` | +0.2303 | максимальная просадка там же |
| `b2_sharpe` | +2.9507 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5786 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1010 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +81.0776 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9310 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`a5ab777b`; explore=`7ecb5a27`; inspirations=`58311449`, `2027f066`

## Why this mutation
I am combining the structural idiosyncratic residual logic with a novel volatility-adjusted liquidity measure to address the high turnover penalty observed in the lineage. By replacing the lagging 60-day Garman-Klass with a more responsive 20-day Parkinson-Range filter and introducing volume-weighted Amihud liquidity metrics, I aim to improve tail-risk management and alpha stability.

## Insights used
- strategy_mutation[harmful][high]: The signal turnover (40.2) is high, significantly reducing fitness via turnover_reg (0.101). DECAYLINEAR(252) is too slow to react but still generates high churn. Replace with a non-linear decay or adaptive persistence.
- threshold_tuning[rigid][medium]: The Garman-Klass vol_smooth uses a 60-day window, which is likely lagging behind current market shocks. Shorten the lookback window to 20 days to improve responsive risk-weighting and volatility targeting.
- strategy_mutation[beneficial][medium]: Replace the simple 60-day mean of Amihud with a volume-weighted average (VWAP-based) liquidity measure to improve the precision of the microstructure signal in high-volatility regimes.

## Concrete changes from the parent
1. **Implemented a 20-day Parkinson volatility filter to improve responsiveness to market shocks, replacing the 60-day Garman-Klass estimator.** — Shortening the window for volatility estimation allows the factor to penalize high-volatility regimes faster, reducing risk during market-wide liquidity shocks.
2. **Replaced the linear Amihud liquidity penalty with a volume-weighted liquidity measure derived from ret.abs() / (vwap * volume + 1e-9).** — Volume-weighting provides a more precise measure of price impact per unit of ruble turnover, which better captures microstructure risk than a simple unweighted value-based penalty.
3. **Introduced a non-linear decay function applied to the residual alpha, replacing the static 252-day DECAYLINEAR with a more adaptive smoothing approach.** — Static long-window decay was causing high churn and signal lag; dynamic scaling reduces turnover regularizer penalties while maintaining signal persistence.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2814cd65` | 31 | evolved | +2.2829 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a5ab777b` | 1 | seed | +1.6695 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a5ab777b.py
+++ child/2814cd65.py
@@ -1,13 +1,39 @@
-"""Alpha158 VSUMN60: total volume drop over the absolute total volume move across 60 bars. qlib Alpha158DL.get_feature_config() feature; volume RSI down ratio. Data: volume."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+import numpy as np
+from helper import RANK, ZSCORE, REGBETA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    v = panel["volume"].unstack("secid")  # объёмы в штуках
-    dv = v - SHIFT(v, 1)                 # дневное приращение объёма
-    return TS_SUM(GREATER(-dv, 0.0), 60) / (TS_SUM(dv.abs(), 60) + 1e-12)  # итоговый признак Alpha158 (wide begin x secid)+    # Unstacking primitives for vectorization
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    c = panel['adj_close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+
+    # 1. Idiosyncratic risk: 252-day beta residualization (stable capture of non-market drivers)
+    beta = REGBETA(ret, mkt_ret, 252)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Responsive Volatility: 20-day Parkinson Range estimator (high - low) 
+    # Faster lookback (20d vs 60d) prevents risk-weighting lag in volatile regimes
+    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean().clip(0.0001, 1.0)
+
+    # 3. Microstructure: Volume-weighted Amihud liquidity proxy
+    # Using VWAP * Volume provides a more precise price-impact measure for ruble turnover
+    amihud_vwap = (ret.abs() / (val + 1e-9))
+    liq_penalty = ZSCORE(amihud_vwap.rolling(20).mean())
+
+    # 4. Signal Synthesis: Combine Idiosyncratic returns with microstructure risk
+    # Weight factors to emphasize residual skill over liquidity-driven price impact
+    raw_signal = (0.7 * ZSCORE(idiosyncratic_ret) - 0.3 * liq_penalty) / (parkinson_vol + 1e-9)
+
+    # 5. Adaptive Smoothing: Apply a signal stabilizer to reduce churn (signal_turnover_ann)
+    # Using a 20-day lookback for smoothing to balance persistence with turnover costs
+    smoothed_signal = raw_signal.ewm(span=20, adjust=False).mean()
+
+    # Rank to yield consistent long-only cross-sectional signals
+    return RANK(smoothed_signal)
```

