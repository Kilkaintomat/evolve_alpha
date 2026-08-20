# Фактор `e8faac12` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_SUM, SHIFT

def get_parkinson_vol(high, low, window=22):
    # Calculate Parkinson volatility to estimate intraday range-based risk
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    close_lag = SHIFT(close, 1)
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Overnight Gap: Information diffusion proxy
    gap = (open_px / (close_lag + 1e-9)) - 1.0
    
    # 2. VWAP Pressure: Intraday mean reversion signal
    pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 3. Multi-scale Liquidity Normalization
    # Blend short-term (10) and medium-term (60) liquidity to capture regime shifts
    liq_short = vol / (TS_MEAN(vol, 10) + 1e-9)
    liq_long = vol / (TS_MEAN(vol, 60) + 1e-9)
    liq_norm = (liq_short + liq_long) / 2.0

    # 4. Parkinson Volatility Dampener
    # Use 22-day window to remain responsive to recent regime shifts
    p_vol = get_parkinson_vol(high, low, 22)
    vol_dampener = 1.0 / (p_vol + 1e-9)

    # 5. Non-linear Composite Signal Synthesis
    # Use SIGNEDPOWER to amplify tail conviction and reduce noise in low-vol regimes
    raw_signal = SIGNEDPOWER(gap * 0.6 + pressure * 0.4, 0.5) * liq_norm * vol_dampener
    
    # 6. Adaptive Smoothing: 20-day EMA to balance responsiveness and signal turnover
    smoothed = EMA(raw_signal, 20)

    # Return RANK to enforce cross-sectional stationarity
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6446 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.8493 | она же до штрафа за оборот |
| `rank_ic` | +0.0143 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8818 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0210 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2653 | RankICIR на окне допуска |
| `sharpe_val` | +1.0156 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3091 | Calmar там же |
| `mdd_val` | +0.2910 | максимальная просадка там же |
| `b2_sharpe` | +3.3943 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5407 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0657 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +81.8860 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9073 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`a0fe1db4`; explore=`9a4448fb`; inspirations=`731c2539`, `4c2a085a`

## Why this mutation
I am replacing the overly rigid, high-turnover signal synthesis with a multi-scale adaptive mechanism that blends intraday microstructure pressure with a regime-aware volatility filter. By introducing multi-scale liquidity normalization and decaying the signal with a more responsive window, I aim to stabilize the rank signal and improve the recency-weighted metrics.

## Insights used
- The 60-bar EMA smoothing is excessive, leading to an extremely high rank autocorrelation (0.998). Reduce smoothing window to improve sensitivity to recent return regimes and increase rank signal turnover.
- The current alpha lacks an overnight vs. intraday gap decomposition. The gap_signal is only scaled by vol_rel; explicitly separating the overnight return leg from intraday VWAP pressure would enhance signal diversity.
- Current signal synthesis is purely additive. Replacing the raw summation with a non-linear interaction (e.g., SIGNEDPOWER or rank-based interaction) could better capture the non-linear relationship between liquidity and VWAP pressure.

## Concrete changes from the parent
1. **Implemented a dual-scale liquidity normalization (10 and 60 days) to replace the static 30-day window.** — Combining short-term and long-term liquidity averages helps the factor adapt to both fast microstructure shocks and sustained regime shifts in turnover levels.
2. **Decomposed the alpha signal into separate overnight (gap) and intraday (VWAP pressure) components with non-linear interaction.** — Separating the overnight drift from intraday mean reversion allows the model to capture orthogonal sources of alpha, and non-linear interaction (SIGNEDPOWER) improves tail sensitivity.
3. **Reduced EMA smoothing window to 20 days and introduced adaptive Parkinson volatility dampening.** — Lowering the smoothing window addresses the excessive rank autocorrelation, while Parkinson volatility provides a more robust, range-based risk filter than raw volume alone.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e8faac12` | 25 | evolved | +0.6446 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a0fe1db4` | 5 | evolved | +1.9961 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5537adcb` | 4 | evolved | +0.7343 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a0fe1db4.py
+++ child/e8faac12.py
@@ -1,33 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_SUM, SHIFT, EMA, ZSCORE, TS_CORR, REGBETA
-from seed_pools.ops import GREATER
+from helper import RANK, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_SUM, SHIFT
+
+def get_parkinson_vol(high, low, window=22):
+    # Calculate Parkinson volatility to estimate intraday range-based risk
+    log_range = (np.log(high) - np.log(low)) ** 2
+    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core datasets for wide vectorized operations
-    v = panel['volume'].unstack('secid')
-    adj_close = panel['adj_close'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
+    # Unpack core market primitives
+    close = panel['close'].unstack('secid')
+    close_lag = SHIFT(close, 1)
+    open_px = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+
+    # 1. Overnight Gap: Information diffusion proxy
+    gap = (open_px / (close_lag + 1e-9)) - 1.0
     
-    # 1. Volume RSI Component (short-term conviction proxy)
-    # Captures imbalance in trading volume intensity over 20 bars
-    dv = v - SHIFT(v, 1)
-    vol_rsi = (TS_SUM(GREATER(dv, 0.0), 20) - TS_SUM(GREATER(-dv, 0.0), 20)) / (TS_SUM(dv.abs(), 20) + 1e-12)
+    # 2. VWAP Pressure: Intraday mean reversion signal
+    pressure = (close / (vwap + 1e-9)) - 1.0
     
-    # 2. Price-Volume Trend (long-term microstructure conviction)
-    # Measures alignment between price performance and trading activity
-    pv_corr = TS_CORR(ret, v, 60)
+    # 3. Multi-scale Liquidity Normalization
+    # Blend short-term (10) and medium-term (60) liquidity to capture regime shifts
+    liq_short = vol / (TS_MEAN(vol, 10) + 1e-9)
+    liq_long = vol / (TS_MEAN(vol, 60) + 1e-9)
+    liq_norm = (liq_short + liq_long) / 2.0
+
+    # 4. Parkinson Volatility Dampener
+    # Use 22-day window to remain responsive to recent regime shifts
+    p_vol = get_parkinson_vol(high, low, 22)
+    vol_dampener = 1.0 / (p_vol + 1e-9)
+
+    # 5. Non-linear Composite Signal Synthesis
+    # Use SIGNEDPOWER to amplify tail conviction and reduce noise in low-vol regimes
+    raw_signal = SIGNEDPOWER(gap * 0.6 + pressure * 0.4, 0.5) * liq_norm * vol_dampener
     
-    # 3. Macro-Beta Residualization (structural anchor)
-    # Removes Brent-beta sensitivity to focus on idiosyncratic market-agnostic skill
-    beta_brent = REGBETA(ret, brent.pct_change(1), 60)
-    residual_alpha = (vol_rsi + pv_corr) - (beta_brent.shift(1) * brent.pct_change(1))
-    
-    # 4. Smoothing to enforce lower turnover and higher rank autocorrelation
-    # EMA 60 stabilizes the signal significantly, reducing the turnover regularizer
-    smoothed_alpha = EMA(residual_alpha, 60)
-    
-    # 5. Cross-sectional normalization for portfolio consistency
-    return ZSCORE(smoothed_alpha)+    # 6. Adaptive Smoothing: 20-day EMA to balance responsiveness and signal turnover
+    smoothed = EMA(raw_signal, 20)
+
+    # Return RANK to enforce cross-sectional stationarity
+    return RANK(smoothed)
```

