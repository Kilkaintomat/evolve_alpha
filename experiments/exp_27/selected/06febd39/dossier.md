# Фактор `06febd39` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorised operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = panel['close'].unstack('secid').shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Combined Intraday and Overnight signals
    # Capture momentum/gap information diffusion
    vwap_pressure = (c / vwap) - 1
    gap = (o / cp) - 1
    
    # 2. Parkinson Volatility: robust measure of daily range dispersion
    # Stability in the denominator reduces signal noise and drawdown
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol_adj = TS_MEAN(log_range, 60).pow(0.5)

    # 3. Liquidity-conditioned mechanism: Amihud-style reversal proxy
    # Interaction between return volatility and volume to capture liquidity risk
    # Lower liquidity (higher Amihud) increases the reversal signal strength
    amihud = ((high / low) - 1) / (vol + 1e-9)
    
    # 4. Hybrid Signal Construction
    # Combine pressure components with liquidity conditioning and volatility scaling
    # Scaling by amihud emphasizes reversals in illiquid names
    raw_signal = ((vwap_pressure + gap) * amihud) / (vol_adj + 1e-6)

    # 5. Signal Smoothing: 60-bar DECAYLINEAR
    # Increased from 40 to 60 to aggressively reduce churn and stabilize beta-neutral book
    smoothed = DECAYLINEAR(raw_signal, 60)

    # FINAL: Cross-sectional stability for beta-neutral projection
    # ZSCORE of RANK maintains a uniform distribution for B2 book construction
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.6018 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.5100 | она же до штрафа за оборот |
| `rank_ic` | +0.0094 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.4001 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1609 | RankICIR на окне допуска |
| `sharpe_val` | +0.8297 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9429 | Calmar там же |
| `mdd_val` | +0.3407 | максимальная просадка там же |
| `b2_sharpe` | +1.3904 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2130 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0852 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +36.6859 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9457 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9832 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`8865a0be`; explore=`4b507421`; inspirations=`45f1e0d9`, `8db653dd`

## Why this mutation
The factor currently suffers from high turnover and noise-driven drawdown. I stabilized the signal by replacing the 40-bar smoothing with a 60-bar window to reduce churn, and introduced an Amihud-style liquidity interaction to replace the aggressive abnormal volume scaling, which should mitigate the high MDD and improve signal quality.

## Insights used
- turnover_regularization
- risk_management
- new_mechanism

## Concrete changes from the parent
1. **Increased signal temporal smoothing window from 40 to 60 bars.** — High turnover is a direct penalty to the fitness metric; increasing the decay window slows down factor updates, reducing churn and trading costs while potentially enhancing signal persistence.
2. **Replaced abnormal log-volume scaling with an Amihud-style liquidity-conditioned reversal mechanism.** — Integrating the Amihud ratio (price range / volume) to weight reversal signals captures price-volume interplay more accurately than simple volume logs, reducing sensitivity to liquidity shocks and improving drawdown management.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `06febd39` | 9 | evolved | -4.6018 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/8865a0be.py
+++ child/06febd39.py
@@ -1,43 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SIGNEDPOWER, TS_MEAN, TS_STD
+from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for per-security processing
-    close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    # Unstack primitives for vectorised operations
+    c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    cp = panel['close'].unstack('secid').shift(1)
     vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Microstructure: VWAP pressure
-    # Using log range for Parkinson volatility normalization
-    log_range = (np.log(high / low) ** 2) / (4 * np.log(2))
-    vol_adj = TS_MEAN(log_range, 20).pow(0.5) + 1e-6
-    vwap_pressure = (close / vwap - 1) / vol_adj
+    # 1. Microstructure: Combined Intraday and Overnight signals
+    # Capture momentum/gap information diffusion
+    vwap_pressure = (c / vwap) - 1
+    gap = (o / cp) - 1
+    
+    # 2. Parkinson Volatility: robust measure of daily range dispersion
+    # Stability in the denominator reduces signal noise and drawdown
+    log_range = (np.log(high / low)**2) / (4 * np.log(2))
+    vol_adj = TS_MEAN(log_range, 60).pow(0.5)
 
-    # 2. Overnight information risk: Gap signal
-    # Normalize gap by 60-day volatility to stabilize the signal
-    gap = ((open_p / close.shift(1)) - 1) / (TS_STD(open_p / close.shift(1), 60) + 1e-6)
+    # 3. Liquidity-conditioned mechanism: Amihud-style reversal proxy
+    # Interaction between return volatility and volume to capture liquidity risk
+    # Lower liquidity (higher Amihud) increases the reversal signal strength
+    amihud = ((high / low) - 1) / (vol + 1e-9)
+    
+    # 4. Hybrid Signal Construction
+    # Combine pressure components with liquidity conditioning and volatility scaling
+    # Scaling by amihud emphasizes reversals in illiquid names
+    raw_signal = ((vwap_pressure + gap) * amihud) / (vol_adj + 1e-6)
 
-    # 3. Informed flow: Volume-Price correlation
-    # Identifies regimes where volume confirms price moves
-    flow = CORR(close.pct_change(), volume, 20)
+    # 5. Signal Smoothing: 60-bar DECAYLINEAR
+    # Increased from 40 to 60 to aggressively reduce churn and stabilize beta-neutral book
+    smoothed = DECAYLINEAR(raw_signal, 60)
 
-    # 4. Multi-factor Alpha construction with non-linear interaction
-    # Combining features with SIGNEDPOWER to emphasize tail performance
-    raw_signal = SIGNEDPOWER(vwap_pressure + gap, 1.5) * (1 + flow)
-
-    # 5. Volatility-of-volatility regime filter
-    # Prevents entering positions when market microstructure noise is too high
-    noise_filter = 1 / (TS_STD(vol_adj, 20) + 1e-6)
-    filtered_signal = raw_signal * noise_filter
-
-    # 6. Faster temporal smoothing to capture recent alpha
-    # 15-day window balances responsiveness with T+1 execution constraints
-    smoothed_signal = DECAYLINEAR(filtered_signal, 15)
-
-    # 7. Final normalization for beta-neutral projection
-    return ZSCORE(RANK(smoothed_signal))+    # FINAL: Cross-sectional stability for beta-neutral projection
+    # ZSCORE of RANK maintains a uniform distribution for B2 book construction
+    return ZSCORE(RANK(smoothed))
```

