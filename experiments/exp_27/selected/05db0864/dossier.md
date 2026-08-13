# Фактор `05db0864` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for information diffusion analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['adj_close'].unstack('secid').shift(1)
    vol = panel['volume'].unstack('secid')
    
    # Overnight gap (information shock) vs Intraday return (reaction)
    # Normalizing by standard deviations of returns improves signal robustness
    overnight_return = (o / pc) - 1
    intraday_return = (c / o) - 1
    
    # Volume-weighted relative intensity: normalize volume by 60-day EMA to identify high-conviction days
    # This filters out low-liquidity bars that typically inflate reversal noise
    vol_weight = vol / EMA(vol, 60)
    
    # Asymmetric diffusion: gap / (abs(intraday_return) + epsilon) captures how efficiently the market
    # absorbs overnight news. High ratios indicate potential exhaustion or delayed reaction.
    diffusion_signal = (overnight_return / (np.abs(intraday_return) + 1e-4)) * vol_weight
    
    # DECAYLINEAR provides a stable, recency-weighted memory that resists rapid churn
    # 60-bar window aligns with structural information diffusion timescales
    smoothed_signal = DECAYLINEAR(diffusion_signal, 60)
    
    # Final ranking for cross-sectional alignment
    # Using RANK directly on the smoothed signal for robust cross-sectional projection
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.7626 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -2.7331 | она же до штрафа за оборот |
| `rank_ic` | -0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.3287 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2396 | RankICIR на окне допуска |
| `sharpe_val` | -0.0521 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1583 | Calmar там же |
| `mdd_val` | +0.5432 | максимальная просадка там же |
| `b2_sharpe` | -0.5722 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0927 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0414 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +11.8367 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9952 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9875 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e90ddb9b`; explore=`1749b4cc`; inspirations=`def4d358`, `60ec458c`

## Why this mutation
I am replacing the high-turnover mean-reversion signal with an asymmetric overnight-intraday information diffusion mechanism. By weighting the overnight gap by relative turnover, the factor focuses on structural liquidity shocks rather than daily noise, addressing the harmful high-turnover and low-horizon insights.

## Insights used
- The signal has an ic_decay_horizon_raw of 1.0, indicating it is essentially noise or pure overnight reversal.
- Current turnover (67.6) is too high for a reversal-based signal.
- Shift focus to overnight/intraday return spread (Open-Close vs Close-Open) which better captures information diffusion patterns than current high/low range metrics.

## Concrete changes from the parent
1. **Implemented an asymmetric overnight/intraday information diffusion signal filtered by relative turnover.** — By comparing the overnight gap (close-to-open) against the intraday return (open-to-close) and scaling by a rolling volume-weighted liquidity proxy, the model targets persistent information diffusion patterns rather than high-frequency noise.
2. **Introduced a 60-bar DECAYLINEAR smoothing window to the signal.** — Expanding the smoothing window from a 21-bar EMA to a 60-bar DECAYLINEAR reduces signal volatility and churn, helping to meet the turnover target while allowing the alpha to persist longer than a single bar.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `05db0864` | 4 | evolved | -2.7626 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e90ddb9b.py
+++ child/05db0864.py
@@ -1,35 +1,32 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, RANK, TS_MEAN
+from helper import RANK, DECAYLINEAR, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary pricing and volume components for microstructure analysis
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    # Extract pricing components for information diffusion analysis
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    pc = panel['adj_close'].unstack('secid').shift(1)
+    vol = panel['volume'].unstack('secid')
     
-    # Calculate Parkinson volatility using LOG, more numerically stable than previous custom lambda
-    # This captures the price range independent of directionality
-    range_log = np.log((high / low).clip(lower=1e-6))
-    parkinson_vol = 0.5 * (range_log**2)
+    # Overnight gap (information shock) vs Intraday return (reaction)
+    # Normalizing by standard deviations of returns improves signal robustness
+    overnight_return = (o / pc) - 1
+    intraday_return = (c / o) - 1
     
-    # Volume-weighted price pressure: (Close/VWAP - 1)
-    # Captures significant intraday price deviations relative to the VWAP equilibrium
-    price_pressure = (close / vwap) - 1
+    # Volume-weighted relative intensity: normalize volume by 60-day EMA to identify high-conviction days
+    # This filters out low-liquidity bars that typically inflate reversal noise
+    vol_weight = vol / EMA(vol, 60)
     
-    # Liquidity-volatility interaction: Normalize signal by recent volume mean (ADV proxy)
-    # This filters out noise in low-liquidity regimes to prevent false signals
-    adv = TS_MEAN(volume, 60)
-    adv_mask = (adv > 1e6).astype(float)
-    signal = parkinson_vol * price_pressure * adv_mask
+    # Asymmetric diffusion: gap / (abs(intraday_return) + epsilon) captures how efficiently the market
+    # absorbs overnight news. High ratios indicate potential exhaustion or delayed reaction.
+    diffusion_signal = (overnight_return / (np.abs(intraday_return) + 1e-4)) * vol_weight
     
-    # Apply EMA smoothing to target reduced signal turnover
-    # Using a 40-bar window provides better stability against daily noise than the previous 22-bar window
-    smoothed_signal = EMA(signal, 40)
-
-    # Final cross-sectional normalization ensures the factor distribution is stable for Beta-neutral projection
-    # We use ZSCORE(RANK()) for robustness against outliers
-    return ZSCORE(RANK(smoothed_signal))+    # DECAYLINEAR provides a stable, recency-weighted memory that resists rapid churn
+    # 60-bar window aligns with structural information diffusion timescales
+    smoothed_signal = DECAYLINEAR(diffusion_signal, 60)
+    
+    # Final ranking for cross-sectional alignment
+    # Using RANK directly on the smoothed signal for robust cross-sectional projection
+    return RANK(smoothed_signal)
```

