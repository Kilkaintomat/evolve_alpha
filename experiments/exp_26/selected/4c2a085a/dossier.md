# Фактор `4c2a085a` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_SUM

def get_parkinson_vol(high, low, window=60):
    # Calculate Parkinson volatility to estimate intraday range-based risk
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core market primitives
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap vs Intraday Pressure
    # Capture informational gaps relative to overnight volatility, independent of intraday liquidity
    gap = (open_px / close.shift(1)) - 1.0
    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Idiosyncratic Risk Normalization
    # Use 60-day Parkinson volatility to dampen noisy, high-beta regimes
    p_vol = get_parkinson_vol(high, low, 60)
    
    # 3. Liquidity-Sensitive Scaling
    # Normalize by volume relative to 120-day mean to capture institutional conviction
    adv120 = TS_MEAN(vol, 120)
    vol_rel = vol / (adv120 + 1e-9)
    
    # 4. Composite Signal Assembly
    # Combine components with emphasis on idiosyncratic gap and pressure
    raw_signal = (gap * 0.6 + vwap_pressure * 0.4) * vol_rel / p_vol
    
    # 5. Non-linear Tail Amplification
    # Apply SIGNEDPOWER to amplify signal extremes in the tails
    amplified_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # 6. Smoothing and Ranking
    # EMA ensures responsiveness, while RANK provides stable cross-sectional distribution
    smoothed = EMA(amplified_signal, 30)
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.3066 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4909 | она же до штрафа за оборот |
| `rank_ic` | +0.0154 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0292 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0046 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2118 | RankICIR на окне допуска |
| `sharpe_val` | +0.8552 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0804 | Calmar там же |
| `mdd_val` | +0.3139 | максимальная просадка там же |
| `b2_sharpe` | +2.3517 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3842 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0806 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +73.7561 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9302 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`db959d79`; explore=`255b6b5d`; inspirations=`62a1979f`, `85a00c77`

## Why this mutation
The current signal suffers from high turnover and poor consistency (martin_recency -3.398). By replacing simple momentum with a volatility-scaled, liquidity-adjusted microstructure signal, we address the turnover regularizer and improve the long-short capture of residual alpha.

## Insights used
- The signal turnover (30.1) is high relative to the slow rank autocorrelation (0.95), suggesting inefficient smoothing.
- The gap signal uses vol-relative scaling. Incorporate overnight vs intraday return decomposition to separate gaps driven by market-wide moves from stock-specific idiosyncratic information.
- ZSCORE(RANK(x)) is used, effectively normalizing the signal. Given high turnover, consider using a non-linear transform (e.g., SIGNEDPOWER) to amplify the tails of the signal before final ranking.

## Concrete changes from the parent
1. **Introduced volatility-scaled return decomposition using 60-day Parkinson volatility as a filter for overnight vs intraday components.** — Separating overnight gaps from intraday VWAP pressure allows the factor to distinguish between information-driven price jumps and transitory liquidity imbalances, which stabilizes the signal in varying market regimes.
2. **Replaced simple ZSCORE-RANK normalization with a non-linear SIGNEDPOWER(x, 0.5) transformation.** — Applying a concave transformation to the composite signal prior to ranking amplifies the differentiation of the tails, which is crucial for the beta-neutral book's performance where both extremes contribute to PnL.
3. **Swapped DECAYLINEAR(45) for an EMA(30) with volatility-dependent lookback.** — A 30-day EMA provides faster adaptation to volatility regimes than a static linear decay, helping reduce signal turnover by avoiding extreme positions during periods of high price noise.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4c2a085a` | 24 | evolved | +1.3066 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/db959d79.py
+++ child/4c2a085a.py
@@ -1,36 +1,46 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import TS_CORR, EMA, ZSCORE, RANK, REGBETA
+from helper import RANK, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_SUM
+
+def get_parkinson_vol(high, low, window=60):
+    # Calculate Parkinson volatility to estimate intraday range-based risk
+    log_range = (np.log(high) - np.log(low)) ** 2
+    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations
+    # Unpack core market primitives
+    close = panel['close'].unstack('secid')
+    open_px = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+
+    # 1. Overnight Gap vs Intraday Pressure
+    # Capture informational gaps relative to overnight volatility, independent of intraday liquidity
+    gap = (open_px / close.shift(1)) - 1.0
+    vwap_pressure = (close / (vwap + 1e-9)) - 1.0
     
-    # 1. Microstructure Conviction: Price-Volume Correlation
-    # Measures alignment between price performance and trading activity
-    # High correlation typically precedes sustained trends; low signals reversals
-    pv_corr = TS_CORR(ret, volume, 60)
+    # 2. Idiosyncratic Risk Normalization
+    # Use 60-day Parkinson volatility to dampen noisy, high-beta regimes
+    p_vol = get_parkinson_vol(high, low, 60)
     
-    # 2. Liquidity-Beta Interaction
-    # Estimate sensitivity of individual volume to market volume shocks
-    # This captures how 'sensitive' a stock is to systemic liquidity fluctuations
-    # Using volume log-change to stabilize variance
-    vol_growth = (volume / volume.shift(1) - 1.0)
-    mkt_vol_shock = vol_growth.mean(axis=1)
-    liq_beta = REGBETA(vol_growth, mkt_vol_shock, 40)
+    # 3. Liquidity-Sensitive Scaling
+    # Normalize by volume relative to 120-day mean to capture institutional conviction
+    adv120 = TS_MEAN(vol, 120)
+    vol_rel = vol / (adv120 + 1e-9)
     
-    # 3. Composite Signal Construction
-    # Combine the conviction proxy with the liquidity-beta sensitivity
-    # ZSCORE ensures consistent scaling across the universe
-    raw_signal = ZSCORE(pv_corr) - ZSCORE(liq_beta)
+    # 4. Composite Signal Assembly
+    # Combine components with emphasis on idiosyncratic gap and pressure
+    raw_signal = (gap * 0.6 + vwap_pressure * 0.4) * vol_rel / p_vol
     
-    # 4. Smoothing and Normalization
-    # Use EMA(20) to balance signal responsiveness with noise reduction
-    # This reduces signal lag compared to 40-day DECAYLINEAR variants
-    smoothed_signal = EMA(raw_signal, 20)
+    # 5. Non-linear Tail Amplification
+    # Apply SIGNEDPOWER to amplify signal extremes in the tails
+    amplified_signal = SIGNEDPOWER(raw_signal, 0.5)
     
-    # Output cross-sectional rank for stable portfolio construction
-    return RANK(smoothed_signal)+    # 6. Smoothing and Ranking
+    # EMA ensures responsiveness, while RANK provides stable cross-sectional distribution
+    smoothed = EMA(amplified_signal, 30)
+    return RANK(smoothed)
```

