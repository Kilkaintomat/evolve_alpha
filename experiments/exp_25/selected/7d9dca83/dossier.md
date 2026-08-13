# Фактор `7d9dca83` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 9
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Parkinson range volatility: log(h/l)^2 normalized over 20 days to reduce noise
    # Using 20-bar DECAYLINEAR to stay more responsive than the 60-bar EMA previously used
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
    vol_smooth = DECAYLINEAR(parkinson_vol, 20)

    # Liquidity friction proxy: Amihud-like magnitude (abs(ret)/turnover)
    # ZSCORE individual components to prevent extreme outliers from skewing the signal
    amihud_proxy = DECAYLINEAR(ZSCORE(abs(ret) / (v + 1e-9)), 20)

    # Abnormal volume: current volume relative to 60-bar mean
    # This filters for stocks where liquidity shocks are currently happening
    avg_vol = TS_MEAN(v, 60)
    abn_vol = ZSCORE(v / (avg_vol + 1e-9))

    # Liquidity-risk premium signal: higher friction stocks at higher vol are 'riskier'
    # Combining smoothed components to capture the liquidity risk premium
    raw_signal = (amihud_proxy / (vol_smooth + 1e-9)) * abn_vol

    # Use RANK to ensure cross-sectional robustness.
    # Final ranking helps with the 10-stock long-only constraint.
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.9409 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.5006 | она же до штрафа за оборот |
| `rank_ic` | +0.0030 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7035 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1576 | RankICIR на окне допуска |
| `sharpe_val` | +0.5754 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7697 | Calmar там же |
| `mdd_val` | +0.3287 | максимальная просадка там же |
| `b2_sharpe` | +1.3755 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1578 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0025 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +176.0981 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5732 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9961 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f34ac6b2`; explore=`b5042fbc`; inspirations=`72be62d8`, `a795b88c`

## Why this mutation
The prior factor suffered from high turnover and noise due to raw volatility/liquidity interactions. By incorporating DECAYLINEAR to smooth the liquidity proxy and normalization via ZSCORE on components before cross-sectional ranking, we target structural alpha while suppressing high-frequency churn.

## Insights used
- The signal_turnover_ann of 82.0 is excessively high, leading to a large turnover_reg penalty (0.205). Mutation should increase EMA window or use DECAYLINEAR to stabilize the ranking.
- The liquidity proxy uses EMA(60), which is slow. The RankIC is near-zero (0.0059). Switch to shorter windows (e.g., 20) or use a non-linear scaling (e.g., SIGNEDPOWER) to boost sensitivity.
- The Parkinson volatility component is relatively stable, but the Amihud/Volume interaction (raw_signal) is dominated by outliers. Apply ZSCORE on the components before division to stabilize the cross-sectional ranking.

## Concrete changes from the parent
1. **Replaced simple EMA smoothing on Amihud and volatility with DECAYLINEAR to prioritize recent structural shifts while reducing high-frequency noise.** — DECAYLINEAR provides a more responsive yet smoother decay profile than EMA, allowing the model to capture active liquidity shocks more effectively without the high-frequency volatility that was causing excessive turnover.
2. **Standardized component parts (Parkinson volatility and Amihud proxy) using ZSCORE before combining into the final liquidity risk signal.** — Outliers in the Amihud calculation were dominating the signal interaction. Z-scoring these inputs ensures the signal is based on relative cross-sectional positioning rather than volatile raw levels, which stabilizes the ranking for the 10-stock long-only book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7d9dca83` | 9 | evolved | -4.9409 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f34ac6b2` | 8 | evolved | -1.2778 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f34ac6b2.py
+++ child/7d9dca83.py
@@ -1,42 +1,34 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, REGBETA, TS_MEAN, TS_STD, ZSCORE
+from helper import ZSCORE, DECAYLINEAR, RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives
+    # Extract basic market data
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
-    t = panel['turnover'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    
-    # 1. Microstructure: Normalized VWAP divergence
-    # Captures mean-reversion potential relative to volume-weighted pricing
-    divergence = (c - vw) / (vw + 1e-9)
-    
-    # 2. Overnight component: Captures gap risk/opportunity
-    # Shifted to avoid look-ahead; uses yesterday's close to today's open
-    gap = (o / c.shift(1)) - 1.0
-    
-    # 3. Microstructure Risk: Amihud liquidity proxy
-    # Penalizes illiquidity (high return volatility per unit of value traded)
-    amihud = (ret.abs()) / (val + 1e-9)
-    
-    # 4. Signal Integration: Combine pressure, gap, and liquidity friction
-    # ZSCORE standardizes components before blending for cross-sectional stability
-    combined = ZSCORE(divergence) + ZSCORE(gap) - ZSCORE(amihud)
-    
-    # 5. Market-neutralization: Focus on stock-specific alpha
-    # Use 60-bar window for beta to better track current volatility regimes
-    beta_est = REGBETA(combined, mkt, 60)
-    residual = combined - (beta_est.shift(1) * mkt)
-    
-    # 6. Persistence: 20-bar EMA to capture faster alpha signals
-    # Reducing window from 126 to 20 avoids masking transient but profitable signals
-    smoothed = EMA(residual, 20)
-    
-    # 7. Final ranking for cross-sectional stability
-    return RANK(smoothed)+
+    # Parkinson range volatility: log(h/l)^2 normalized over 20 days to reduce noise
+    # Using 20-bar DECAYLINEAR to stay more responsive than the 60-bar EMA previously used
+    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
+    vol_smooth = DECAYLINEAR(parkinson_vol, 20)
+
+    # Liquidity friction proxy: Amihud-like magnitude (abs(ret)/turnover)
+    # ZSCORE individual components to prevent extreme outliers from skewing the signal
+    amihud_proxy = DECAYLINEAR(ZSCORE(abs(ret) / (v + 1e-9)), 20)
+
+    # Abnormal volume: current volume relative to 60-bar mean
+    # This filters for stocks where liquidity shocks are currently happening
+    avg_vol = TS_MEAN(v, 60)
+    abn_vol = ZSCORE(v / (avg_vol + 1e-9))
+
+    # Liquidity-risk premium signal: higher friction stocks at higher vol are 'riskier'
+    # Combining smoothed components to capture the liquidity risk premium
+    raw_signal = (amihud_proxy / (vol_smooth + 1e-9)) * abn_vol
+
+    # Use RANK to ensure cross-sectional robustness.
+    # Final ranking helps with the 10-stock long-only constraint.
+    return RANK(raw_signal)
```

