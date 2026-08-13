# Фактор `4f5bab79` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 10
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Volume-weighted Price-VWAP divergence (pressure)
    # Normalizing with log-volume to prioritize high-conviction trades
    raw_pressure = (c - vw) / (c + 1e-9)
    pressure = raw_pressure * np.log(vol + 1.0)

    # 2. Non-linear interaction: Capture liquidity-pressure exhaustion regimes
    # TS_CORR identifies when price pressure and volume dynamics diverge
    exhaustion = TS_CORR(raw_pressure, vol, 20)

    # 3. Idiosyncratic Alpha: Faster beta-neutral residual return (20-day window)
    # Shortening the window captures faster beta fluctuations for better neutrality
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 4. Volatility Filter: Parkinson range volatility (20-day) to normalize signal friction
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 5. Alpha Assembly: Combine components with non-linear weighting
    # Combine pressure-volume interaction with residual returns
    raw_signal = (ZSCORE(pressure) + ZSCORE(exhaustion) + ZSCORE(res_ret)) / (range_vol + 1e-6)

    # 6. Smoothing: 60-day EMA to balance signal reactivity and turnover
    # Aligning with turnover targets and reducing autocorrelated churn
    smoothed = EMA(raw_signal, 60)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0509 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0871 | она же до штрафа за оборот |
| `rank_ic` | +0.0184 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1946 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1371 | RankICIR на окне допуска |
| `sharpe_val` | +0.3615 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5926 | Calmar там же |
| `mdd_val` | +0.3434 | максимальная просадка там же |
| `b2_sharpe` | +0.1012 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0089 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0189 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +14.4850 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9975 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3dfb2767`; explore=`36fa4cd4`; inspirations=`b68c4a5a`, `ad4f8ad9`

## Why this mutation
I introduced volume-weighted price pressure and non-linear liquidity-pressure interactions to improve idiosyncratic alpha capture, while shortening the beta regression window to capture shorter-term beta fluctuations. These changes address the high signal turnover and poor beta-neutral performance identified in the insights, balancing structural alpha mechanisms with market-neutral rigor.

## Insights used
- The pressure signal (c - vwap) is a strong micro-structure indicator but currently lacks volume-weighting. Strategy: multiply pressure by log(volume) to prioritize high-conviction trades over low-liquidity noise.
- Introduce non-linear interaction by using TS_CORR(pressure, volume) to capture liquidity-pressure exhaustion regimes, which are structurally distinct from current momentum/reversal clones.
- Shorten the REGBETA window to 20 days to capture faster beta fluctuations.

## Concrete changes from the parent
1. **Integrated volume-weighting into the price-pressure mechanism and added a non-linear liquidity-pressure exhaustion component using TS_CORR.** — Volume-weighting filters out low-liquidity noise, while the TS_CORR interaction identifies when liquidity and price dynamics are diverging, signaling potential exhaustion. This increases signal robustness and independence.
2. **Reduced the beta regression window in REGBETA from 60 to 20 days.** — Shorter windows adapt more quickly to changing market environments and factor rotations, improving the accuracy of idiosyncratic residual returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f5bab79` | 10 | evolved | +3.0509 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3dfb2767.py
+++ child/4f5bab79.py
@@ -1,36 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA, SIGNEDPOWER
+from helper import RANK, ZSCORE, EMA, REGBETA, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format for cross-sectional processing
+    # Unstack core inputs to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    
-    # 1. Microstructure: Execution Pressure (Close/VWAP divergence)
-    pressure = (c - vwap) / (c + 1e-9)
-    
-    # 2. Beta-neutral residual return (60-day window)
-    # Captures idiosyncratic momentum distinct from market beta
-    beta = REGBETA(ret, mkt_ret, 60)
-    alpha_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 3. Overnight gap signal
-    gap = (o - prev_c) / (prev_c + 1e-9)
-    
-    # 4. Multiplicative, RANK-normalized signal combination
-    # Use RANK to normalize distributions; use SIGNEDPOWER to amplify high-conviction components
-    # Multiplicative interaction captures stocks that are simultaneously mispriced (pressure) and trending (alpha)
-    raw_signal = SIGNEDPOWER(RANK(pressure), 2) * SIGNEDPOWER(RANK(alpha_ret), 1.5) * SIGNEDPOWER(RANK(gap), 1)
-    
-    # 5. Rapid smoothing to ensure responsiveness to recent market regimes
-    # Using a shorter 5-day DECAYLINEAR ensures the signal decay matches market information life
-    smoothed = DECAYLINEAR(raw_signal, 5)
-    
-    # Final cross-sectional rank for long-only eligibility
+    mkt = panel['mkt_ret'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
+
+    # 1. Microstructure: Volume-weighted Price-VWAP divergence (pressure)
+    # Normalizing with log-volume to prioritize high-conviction trades
+    raw_pressure = (c - vw) / (c + 1e-9)
+    pressure = raw_pressure * np.log(vol + 1.0)
+
+    # 2. Non-linear interaction: Capture liquidity-pressure exhaustion regimes
+    # TS_CORR identifies when price pressure and volume dynamics diverge
+    exhaustion = TS_CORR(raw_pressure, vol, 20)
+
+    # 3. Idiosyncratic Alpha: Faster beta-neutral residual return (20-day window)
+    # Shortening the window captures faster beta fluctuations for better neutrality
+    beta = REGBETA(ret, mkt, 20)
+    res_ret = ret - beta.shift(1) * mkt
+
+    # 4. Volatility Filter: Parkinson range volatility (20-day) to normalize signal friction
+    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
+
+    # 5. Alpha Assembly: Combine components with non-linear weighting
+    # Combine pressure-volume interaction with residual returns
+    raw_signal = (ZSCORE(pressure) + ZSCORE(exhaustion) + ZSCORE(res_ret)) / (range_vol + 1e-6)
+
+    # 6. Smoothing: 60-day EMA to balance signal reactivity and turnover
+    # Aligning with turnover targets and reducing autocorrelated churn
+    smoothed = EMA(raw_signal, 60)
+
+    # Final cross-sectional rank for long-only book participation
     return RANK(smoothed)
```

