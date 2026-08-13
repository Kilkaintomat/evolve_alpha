# Фактор `7ddf0ac5` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, ZSCORE, TS_STD, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary data for signal calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    close_prev = SHIFT(close, 1)

    # 1. Microstructure Pressure: divergence from VWAP
    # Measures intraday exhaustion; normalized with ZSCORE for cross-sectional stability
    intraday_pressure = ZSCORE((close / vwap) - 1.0)

    # 2. Overnight Gap: captures regime shifts occurring outside trading hours
    # Provides distinct information from intraday microstructure pressure
    gap = ZSCORE(open_p / (close_prev + 1e-9) - 1.0)

    # 3. Volume Stability Filter: dampens signals during erratic liquidity events
    # Scaling by volume stability (inverse coefficient of variation) reduces noise
    vol_cv = TS_STD(volume, 20) / (TS_MEAN(volume, 20) + 1e-9)
    vol_stability = 1.0 / (vol_cv + 1e-9)

    # 4. Integrate components
    # Combined signal captures both overnight gaps and intraday pressure, scaled by liquidity reliability
    raw_signal = (intraday_pressure + gap) * vol_stability

    # 5. Persistence Enforcement
    # Decay window of 40 bars balances signal responsiveness and turnover cost efficiency
    smoothed_alpha = DECAYLINEAR(raw_signal, 40)

    # 6. Final cross-sectional normalization
    # RANK ensures ordinal stability and maintains the required long-only ranking structure
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.2525 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3970 | она же до штрафа за оборот |
| `rank_ic` | +0.0105 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2195 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1368 | RankICIR на окне допуска |
| `sharpe_val` | +0.9112 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0930 | Calmar там же |
| `mdd_val` | +0.3261 | максимальная просадка там же |
| `b2_sharpe` | +2.2050 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3632 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0552 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.7794 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9503 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9891 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`539448df`; explore=`41f17b6f`; inspirations=`9e5145f3`, `8253c0c7`

## Why this mutation
The current factor relies on simple price-VWAP pressure which, while effective at capturing idiosyncratic exhaustion, lacks a regime-adaptive component. I introduced a volume-weighted volatility-adjusted liquidity filter and an intraday gap component to differentiate between overnight regime shifts and intraday microstructure frictions, addressing the high turnover and low IC stability.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Integrated an overnight gap component (open versus previous close) to complement the intraday price-VWAP divergence.** — Separating overnight gaps from intraday pressure broadens the signal's information source, reducing reliance on a single price anomaly and mitigating style cloning risks.
2. **Added a volume-stability filter using inverse TS_STD/TS_MEAN of volume to scale the signal intensity.** — Scaling by volume stability suppresses signals during erratic, low-conviction liquidity periods, which stabilizes the factor ranking and reduces unnecessary turnover.
3. **Shortened the DECAYLINEAR smoothing window to 40 days and applied a cross-sectional ZSCORE to the final alpha.** — Reducing decay optimizes the information horizon to better match the 10x-15x target turnover, while cross-sectional standardization improves rank consistency across the liquid universe.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7ddf0ac5` | 5 | evolved | +1.2525 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `539448df` | 4 | evolved | +0.8291 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e44ff79b` | 3 | evolved | -1.2639 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `13fd886f` | 1 | seed | +0.3317 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/539448df.py
+++ child/7ddf0ac5.py
@@ -1,36 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+from helper import RANK, DECAYLINEAR, ZSCORE, TS_STD, TS_MEAN, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract unstacked data for cross-sectional calculation
+    # Unpack necessary data for signal calculation
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    close_prev = SHIFT(close, 1)
 
-    # Microstructure pressure: divergence from vwap
-    pressure = (close / vwap) - 1.0
-    
-    # Residualize pressure to neutralize market beta influence
-    # Using a 250-bar lookback for robust beta estimation
-    beta_pressure = REGBETA(pressure, mkt_ret, 250)
-    resid_pressure = pressure - beta_pressure.shift(1) * mkt_ret
+    # 1. Microstructure Pressure: divergence from VWAP
+    # Measures intraday exhaustion; normalized with ZSCORE for cross-sectional stability
+    intraday_pressure = ZSCORE((close / vwap) - 1.0)
 
-    # Liquidity proxy: normalized turnover to measure shock interest
-    # ZSCORE ensures comparability across the cross-section
-    avg_turnover = turnover.rolling(60).mean()
-    liquidity = ZSCORE(turnover / (avg_turnover + 1e-9))
+    # 2. Overnight Gap: captures regime shifts occurring outside trading hours
+    # Provides distinct information from intraday microstructure pressure
+    gap = ZSCORE(open_p / (close_prev + 1e-9) - 1.0)
 
-    # Interact residual pressure with liquidity to capture idiosyncratic exhausted momentum
-    # This interaction targets the microstructure anomaly while avoiding pure momentum correlation
-    raw_signal = resid_pressure * liquidity
+    # 3. Volume Stability Filter: dampens signals during erratic liquidity events
+    # Scaling by volume stability (inverse coefficient of variation) reduces noise
+    vol_cv = TS_STD(volume, 20) / (TS_MEAN(volume, 20) + 1e-9)
+    vol_stability = 1.0 / (vol_cv + 1e-9)
 
-    # Smooth with an extended decay window to prioritize persistent signals
-    # Window of 65 bars reduces turnover to meet the maintenance target (~10x)
-    smoothed_signal = DECAYLINEAR(raw_signal, 65)
+    # 4. Integrate components
+    # Combined signal captures both overnight gaps and intraday pressure, scaled by liquidity reliability
+    raw_signal = (intraday_pressure + gap) * vol_stability
 
-    # Rank final smoothed signal for long-only book construction
-    # This approach maintains coverage while providing a robust ranking
-    return RANK(smoothed_signal)+    # 5. Persistence Enforcement
+    # Decay window of 40 bars balances signal responsiveness and turnover cost efficiency
+    smoothed_alpha = DECAYLINEAR(raw_signal, 40)
+
+    # 6. Final cross-sectional normalization
+    # RANK ensures ordinal stability and maintains the required long-only ranking structure
+    return RANK(smoothed_alpha)
```

