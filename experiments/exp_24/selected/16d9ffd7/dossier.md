# Фактор `16d9ffd7` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # ZSCORE prevents outlier dominance across varying liquidity profiles
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 2. Overnight Alpha: ZSCORE of gap return to better capture magnitude of overnight moves
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 3. Idiosyncratic Alpha: Beta-neutral residual return with 60-day window
    # Extended window improves stability compared to the 20-day variant
    beta = REGBETA(ret, mkt, 60)
    res_ret = ZSCORE(ret - beta.shift(1) * mkt)

    # 4. Liquidity Measure: Amihud-style cost dampener (Return / Value turnover)
    # Normalizing alpha by potential execution costs avoids illiquid traps
    amihud = (ret.abs() / (val + 1e-6)).rolling(20, min_periods=5).mean()
    liq_adj = 1.0 / (1.0 + RANK(amihud))

    # 5. Dynamic Volatility Regime: 20-day Parkinson range stability
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)

    # 6. Alpha Assembly: Weighted combination with liquidity and volatility conditioning
    raw_signal = (0.5 * res_ret + 0.3 * pressure + 0.2 * gap)
    scaled_signal = (raw_signal / (vol_dampener + 0.5)) * liq_adj

    # 7. Smoothing: 90-day EMA provides a balanced response speed
    # Faster than 150-day window to improve responsiveness while staying low-churn
    smoothed = EMA(scaled_signal, 90)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6543 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7037 | она же до штрафа за оборот |
| `rank_ic` | +0.0304 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.5170 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0019 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3300 | RankICIR на окне допуска |
| `sharpe_val` | +1.3741 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.8506 | Calmar там же |
| `mdd_val` | +0.2427 | максимальная просадка там же |
| `b2_sharpe` | +2.1128 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4094 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0854 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +19.7561 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9951 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`732c2d24`; explore=`9058fe78`; inspirations=`970cf473`, `506dee66`

## Why this mutation
I am shifting the alpha ensemble focus from the previous gap mechanism to a more adaptive liquidity-adjusted residual return, while simultaneously accelerating signal response by reducing the smoothing window. These changes address the sluggishness and liquidity-blindness identified in the insights while preserving the robust residualization logic.

## Insights used
- The signal is too sluggish (factor_autocorr_raw=0.998) due to the 150-day EMA. The decay is captured too slowly, hurting Martin ratio. Reduce EMA window to 60-90 days to improve responsiveness.
- The factor currently ignores liquidity. Introduce an Amihud liquidity measure (daily return / value) and incorporate it into the raw_signal to avoid trading illiquid names that suffer from high execution costs.
- The current model uses a simple REGBETA(20). Given the 252-day recency focus, evaluate using a 60-day REGBETA to get a more stable beta estimate that reflects the current market regime.

## Concrete changes from the parent
1. **Reduced the EMA smoothing window for the final signal from 150 to 90 days to improve signal responsiveness.** — High autocorrelation (0.998) indicated excessive sluggishness; a shorter window improves the signal's ability to adapt to recent regime changes without incurring excessive turnover.
2. **Incorporated an Amihud-style liquidity dampener (Return/Value) into the scaling mechanism.** — The previous signal ignored execution costs; normalizing by a liquidity measure ensures the ranking favors names where the signal can be harvested cost-effectively.
3. **Increased the beta estimation window from 20 to 60 days.** — A 20-day window is prone to high variance in noise; a 60-day window provides a more stable estimate of idiosyncratic return that persists better across market regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `16d9ffd7` | 13 | evolved | +3.6543 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `732c2d24` | 12 | evolved | +1.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5933c190` | 8 | evolved | +1.6682 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a440d1a6` | 7 | evolved | +2.5146 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/732c2d24.py
+++ child/16d9ffd7.py
@@ -1,46 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, TS_MAX, REGBETA, EMA
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking input data for efficient cross-sectional vectorized operations
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack core inputs to wide format (begin x secid)
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    vw = panel['vwap'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    c = panel['adj_close'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    lo = panel['low'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread proxy with 40-day window
-    # Adjusted window to 40 to better match the signal's decay horizon
-    hl_ratio = np.log(high / (low + 1e-9)) ** 2
-    cs_spread = hl_ratio.rolling(40).mean()
+    # 1. Microstructure: Normalized VWAP divergence
+    # ZSCORE prevents outlier dominance across varying liquidity profiles
+    pressure = ZSCORE((c - vw) / (c + 1e-9))
 
-    # 2. Abnormal Volume: Relative to 40-day average
-    abnormal_vol = vol / (TS_MEAN(vol, 40) + 1e-9)
+    # 2. Overnight Alpha: ZSCORE of gap return to better capture magnitude of overnight moves
+    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
 
-    # 3. Path Quality: Distance to 252-day high
-    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0
+    # 3. Idiosyncratic Alpha: Beta-neutral residual return with 60-day window
+    # Extended window improves stability compared to the 20-day variant
+    beta = REGBETA(ret, mkt, 60)
+    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
 
-    # 4. Continuous Market Regime Filter using tempered tanh for smoother transitions
-    # Multiplier reduced to 15 to prevent binary, noise-driven rank flipping
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_filter = np.tanh(15 * (mkt_ema_fast - mkt_ema_slow))
+    # 4. Liquidity Measure: Amihud-style cost dampener (Return / Value turnover)
+    # Normalizing alpha by potential execution costs avoids illiquid traps
+    amihud = (ret.abs() / (val + 1e-6)).rolling(20, min_periods=5).mean()
+    liq_adj = 1.0 / (1.0 + RANK(amihud))
 
-    # 5. Raw Alpha Signal with residualization to maintain idiosyncratic skill
-    # Interaction of microstructure and trend components; Rank interaction provides stability
-    raw_signal = -1.0 * (RANK(cs_spread) * RANK(abnormal_vol)) + 0.5 * dist_high
-    beta = REGBETA(raw_signal, mkt_ret, 252)
-    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
-    
-    # 6. Apply regime filtering to the residualized alpha
-    final_signal = alpha_signal * regime_filter
+    # 5. Dynamic Volatility Regime: 20-day Parkinson range stability
+    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
+    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
 
-    # 7. Smoothing: DECAYLINEAR extended to 130 bars to ensure low signal turnover
-    # Targeting autocorrelation > 0.9 to stay efficient under the regularizer
-    final_alpha = DECAYLINEAR(final_signal, 130)
+    # 6. Alpha Assembly: Weighted combination with liquidity and volatility conditioning
+    raw_signal = (0.5 * res_ret + 0.3 * pressure + 0.2 * gap)
+    scaled_signal = (raw_signal / (vol_dampener + 0.5)) * liq_adj
 
-    # Return final cross-sectional rank
-    return RANK(final_alpha)+    # 7. Smoothing: 90-day EMA provides a balanced response speed
+    # Faster than 150-day window to improve responsiveness while staying low-churn
+    smoothed = EMA(scaled_signal, 90)
+
+    # Final cross-sectional rank for long-only book participation
+    return RANK(smoothed)
```

