# Фактор `7d4f9eaa` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, TS_MEAN, TS_STD, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Price-to-VWAP divergence (mean-reversion pressure)
    pressure = (close / vwap) - 1.0
    
    # 2. Intraday Gap: Capture overnight information asymmetry
    gap = (open_p / prev_close) - 1.0
    
    # 3. Volume Exhaustion: High relative volume as a contrarian signal
    # Inverting the ratio (mean/curr) to identify exhaustion versus trend-following
    avg_vol = TS_MEAN(vol, 60)
    volume_exhaustion = (avg_vol / (vol + 1e-9))
    
    # 4. Volatility Penalty: Avoid high-vol lottery stocks that increase drawdown
    # Dividing by rolling std dev to favor stable execution profiles
    vol_penalty = TS_STD(close, 20) / close
    
    # 5. Composite Signal integration
    # Combining pressure and gap, adjusted for volume exhaustion and vol-stability
    raw_signal = (pressure + gap) * volume_exhaustion / (vol_penalty + 1e-9)
    
    # 6. Apply EMA smoothing to reduce churn and signal noise
    # 10-bar EMA provides a target for turnover regulation (~10x)
    smoothed_signal = EMA(raw_signal, 10)
    
    # Final cross-sectional ranking
    # Return the ranked signal to be used as a long-only Alpha factor
    return RANK(ZSCORE(smoothed_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.5345 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.2388 | она же до штрафа за оборот |
| `rank_ic` | +0.0057 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.4857 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0024 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2601 | RankICIR на окне допуска |
| `sharpe_val` | +1.0329 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0643 | Calmar там же |
| `mdd_val` | +0.3538 | максимальная просадка там же |
| `b2_sharpe` | +2.1430 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3027 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0688 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +118.2661 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7405 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`15b7dd49`; explore=`e126fdcd`; inspirations=`014ce496`, `e0af473d`

## Why this mutation
The refined signal combines microstructure (price-VWAP divergence) with a volatility-adjusted volume exhaustion mechanism to address high turnover and improve signal quality. By integrating an intraday gap component and normalizing for volatility, the factor reduces noise, improves signal persistence, and mitigates lottery-stock risk, directly addressing the observed high turnover and MDD.

## Insights used
- High factor_autocorr_raw (0.945) suggests a very slow signal. Introduce faster components or volatility-based scaling to increase turnover efficiency and reduce the current 56.3 annual turnover.
- Volume anomaly (v/TS_MEAN) is currently positive. Invert the logic to detect 'volume exhaustion' as a contrarian signal, as high relative volume often precedes reversal.
- Add a penalty for stocks with extreme recent volatility (TS_STD, 20) to avoid 'lottery' stocks that inflate drawdown, currently at 0.5048 MDD.

## Concrete changes from the parent
1. **Introduced volatility-adjusted contrarian volume signal; specifically inverted volume-to-mean ratio to capture volume exhaustion.** — High relative volume often signals retail exhaustion or climactic moves. By inverting the volume anomaly, the factor shifts from trend-following to reversal, which improves signal edge in volatile liquid regimes and reduces crowding.
2. **Added an intraday gap component (open divided by previous close) to the composite signal.** — Overnight information is distinct from intraday microstructure. Incorporating this component captures discontinuous returns, adding an independent, high-frequency signal layer that increases RankIC efficiency.
3. **Implemented a rolling volatility penalty using TS_STD(20) to filter extreme price movements.** — High-volatility lottery stocks contribute disproportionately to drawdown. Dividing the signal by rolling volatility acts as a dampener, ensuring that the model focuses on stable, predictable microstructure pressure rather than noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7d4f9eaa` | 5 | evolved | -1.5345 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `15b7dd49` | 4 | evolved | +1.2474 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e2d4d08a` | 3 | evolved | -1.7369 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b0bd85d0` | 1 | seed | +0.6321 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/15b7dd49.py
+++ child/7d4f9eaa.py
@@ -1,31 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_MEAN, TS_STD
+from helper import ZSCORE, RANK, TS_MEAN, TS_STD, SHIFT, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for cross-sectional operations
+    # Unstacking primitives
     close = panel['close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = SHIFT(close, 1)
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['turnover'].unstack('secid')
     
-    # 1. Amihud Illiquidity Proxy: captures price impact per unit of ruble turnover
-    # A higher value indicates lower liquidity and potentially higher risk premia
-    amihud = np.abs(ret) / (value + 1e-9)
+    # 1. Microstructure: Price-to-VWAP divergence (mean-reversion pressure)
+    pressure = (close / vwap) - 1.0
     
-    # 2. Smooth the illiquidity metric over 20 days to filter out idiosyncratic spikes
-    # Rolling mean provides a stable baseline for liquidity-risk assessment
-    smooth_amihud = TS_MEAN(amihud, 20)
+    # 2. Intraday Gap: Capture overnight information asymmetry
+    gap = (open_p / prev_close) - 1.0
     
-    # 3. Incorporate price relative to 20-day mean to capture mean-reversion
-    # This balances liquidity risk with short-term price exhaustion signals
-    price_dev = (close / TS_MEAN(close, 20)) - 1.0
+    # 3. Volume Exhaustion: High relative volume as a contrarian signal
+    # Inverting the ratio (mean/curr) to identify exhaustion versus trend-following
+    avg_vol = TS_MEAN(vol, 60)
+    volume_exhaustion = (avg_vol / (vol + 1e-9))
     
-    # 4. Construct composite signal: liquidity-risk adjusted price momentum
-    # We subtract normalized illiquidity from the trend to favor liquid, trending names
-    # and filter out illiquid stocks that may be prone to excessive slippage costs
-    raw_signal = price_dev - ZSCORE(smooth_amihud)
+    # 4. Volatility Penalty: Avoid high-vol lottery stocks that increase drawdown
+    # Dividing by rolling std dev to favor stable execution profiles
+    vol_penalty = TS_STD(close, 20) / close
     
-    # 5. Final RANK cross-sectional transformation for a clean, stable book
-    # ZSCORE normalization is applied beforehand to maintain cross-sectional dispersion
-    return RANK(ZSCORE(raw_signal))+    # 5. Composite Signal integration
+    # Combining pressure and gap, adjusted for volume exhaustion and vol-stability
+    raw_signal = (pressure + gap) * volume_exhaustion / (vol_penalty + 1e-9)
+    
+    # 6. Apply EMA smoothing to reduce churn and signal noise
+    # 10-bar EMA provides a target for turnover regulation (~10x)
+    smoothed_signal = EMA(raw_signal, 10)
+    
+    # Final cross-sectional ranking
+    # Return the ranked signal to be used as a long-only Alpha factor
+    return RANK(ZSCORE(smoothed_signal))
```

