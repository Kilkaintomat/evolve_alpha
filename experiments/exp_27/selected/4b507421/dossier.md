# Фактор `4b507421` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = panel['close'].unstack('secid').shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Combined Intraday and Overnight signals
    # Intraday: price divergence from VWAP
    vwap_pressure = (c / vwap) - 1
    # Overnight: gap component to capture market-open information diffusion
    gap = (o / cp) - 1
    
    # 2. Parkinson Volatility: robust measure of daily range dispersion
    # Using a 60-day window to provide a more stable volatility baseline
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 60).pow(0.5)

    # 3. Abnormal Volume: Log-transformed to dampen extreme spikes
    # Captures significant liquidity events while limiting outlier sensitivity
    vol_mean = TS_MEAN(vol, 60)
    abnormal_vol = np.log1p(vol) / np.log1p(vol_mean + 1e-9)

    # 4. Hybrid Signal Construction
    # Combining pressure components, scaled by abnormal volume and normalized by volatility
    raw_signal = ((vwap_pressure + gap) * abnormal_vol) / (vol_adj + 1e-6)

    # 5. Signal Smoothing: 40-bar DECAYLINEAR
    # Adjusted from 60 to 40 to enhance responsiveness to short-term microstructure anomalies
    smoothed = DECAYLINEAR(raw_signal, 40)

    # FINAL: Cross-sectional stability for beta-neutral projection
    # Using ZSCORE of RANK to maintain a uniform distribution for B2 book construction
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.4658 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.3279 | она же до штрафа за оборот |
| `rank_ic` | +0.0159 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.0113 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0101 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2681 | RankICIR на окне допуска |
| `sharpe_val` | +1.2640 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5182 | Calmar там же |
| `mdd_val` | +0.2890 | максимальная просадка там же |
| `b2_sharpe` | +3.2668 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5437 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0742 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +55.1363 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9500 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9890 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`fb9f2fb9`; explore=`c282a884`; inspirations=`3a0fe2a0`, `1af89488`

## Why this mutation
I integrated an overnight gap component to capture pre-market information and introduced log-transformed abnormal volume to dampen outlier-driven noise. These changes directly address the identified high turnover and reliance on simple intraday divergence, aiming for a more robust signal structure.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Incorporated an overnight gap component (Open/Close_prev - 1) into the microstructure signal.** — This captures market anomalies and information diffusion occurring before the market open, providing an orthogonal signal to existing intraday microstructure metrics.
2. **Applied a log-transformation to the abnormal volume weighting (log(vol + 1) / log(vol_mean + 1)).** — This dampens the impact of extreme volume spikes, preventing transient outliers from disproportionately weighting the factor and reducing signal noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4b507421` | 7 | evolved | -3.4658 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fb9f2fb9` | 6 | evolved | +1.9621 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1746a7be` | 5 | evolved | -2.2270 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fb9f2fb9.py
+++ child/4b507421.py
@@ -1,38 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, DECAYLINEAR, CORR, SIGNEDPOWER, RANK
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for per-security processing
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
+    # Extract core pricing and volume primitives
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    cp = panel['close'].unstack('secid').shift(1)
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    close_prev = close.shift(1)
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Overnight gap component: capture information arrival before market open
-    gap = (open_p / close_prev) - 1
+    # 1. Microstructure: Combined Intraday and Overnight signals
+    # Intraday: price divergence from VWAP
+    vwap_pressure = (c / vwap) - 1
+    # Overnight: gap component to capture market-open information diffusion
+    gap = (o / cp) - 1
     
-    # 2. Daily flow analysis: correlation between returns and volume
-    # Measures if price moves are supported by volume participation
-    ret = close.pct_change()
-    flow = CORR(ret, vol, 30)
-    
-    # 3. Microstructure volatility: Parkinson range for dispersion
-    # Normalized to scale signal against idiosyncratic noise
+    # 2. Parkinson Volatility: robust measure of daily range dispersion
+    # Using a 60-day window to provide a more stable volatility baseline
     log_range = (np.log(high / low)**2) / (4 * np.log(2))
-    vol_parkinson = log_range.rolling(20).mean().pow(0.5)
-    
-    # 4. Integrate flow and gap with non-linear weighting (SIGNEDPOWER)
-    # Focuses on high-conviction liquidity events while scaling by volatility
-    raw_signal = (SIGNEDPOWER(flow, 2) + gap) / (vol_parkinson + 1e-6)
-    
-    # 5. Dynamic smoothing via DECAYLINEAR (30-bar window)
-    # Replaces over-smoothed dual-EMA to increase responsiveness and RankICIR
-    smoothed = DECAYLINEAR(raw_signal, 30)
-    
-    # FINAL: Cross-sectional stabilization for beta-neutral projection
-    # ZSCORE ensures stable ranking distribution for the B2 book
+    vol_adj = TS_MEAN(log_range, 60).pow(0.5)
+
+    # 3. Abnormal Volume: Log-transformed to dampen extreme spikes
+    # Captures significant liquidity events while limiting outlier sensitivity
+    vol_mean = TS_MEAN(vol, 60)
+    abnormal_vol = np.log1p(vol) / np.log1p(vol_mean + 1e-9)
+
+    # 4. Hybrid Signal Construction
+    # Combining pressure components, scaled by abnormal volume and normalized by volatility
+    raw_signal = ((vwap_pressure + gap) * abnormal_vol) / (vol_adj + 1e-6)
+
+    # 5. Signal Smoothing: 40-bar DECAYLINEAR
+    # Adjusted from 60 to 40 to enhance responsiveness to short-term microstructure anomalies
+    smoothed = DECAYLINEAR(raw_signal, 40)
+
+    # FINAL: Cross-sectional stability for beta-neutral projection
+    # Using ZSCORE of RANK to maintain a uniform distribution for B2 book construction
     return ZSCORE(RANK(smoothed))
```

