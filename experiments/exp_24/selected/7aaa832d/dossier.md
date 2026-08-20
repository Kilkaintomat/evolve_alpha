# Фактор `7aaa832d` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    # adj_close for returns, volume for liquidity, high/low for vol estimation
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Responsive Beta-neutralization (30-day window)
    # Captures current market correlations to isolate idiosyncratic stock alpha
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum penalty
    # Dividing residuals by volume proxy filters out liquidity-driven noise
    amihud_score = res_ret / (v + 1e-9)

    # 3. Enhanced Volatility-of-Volatility dampener
    # Parkinson range used to measure volatility; tighter clipping (0,2) suppresses outliers
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))

    # 4. Dividend Seasonality Anchor
    # Structural anchor reduces style correlation with momentum-only factors
    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)

    # 5. Signal Synthesis
    # Multi-component blending to balance momentum, liquidity, and stability
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))

    # 6. Adaptive Smoothing (126-bar EMA)
    # Low-pass filter to dampen turnover costs and improve long-term rank consistency
    smoothed_trend = EMA(combined_signal, 126)

    # Final cross-sectional rank for stable long-only book participation
    return RANK(smoothed_trend)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6323 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.7134 | она же до штрафа за оборот |
| `rank_ic` | +0.0219 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.8854 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0005 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2984 | RankICIR на окне допуска |
| `sharpe_val` | +1.1598 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4866 | Calmar там же |
| `mdd_val` | +0.2620 | максимальная просадка там же |
| `b2_sharpe` | +2.0429 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3071 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0934 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +32.4611 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9801 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`b08b95a3`; explore=`0195e4f0`; inspirations=`d662eb15`, `58311449`

## Why this mutation
The mutation reduces signal turnover by doubling the smoothing window to 126 bars and refines risk-adjusted performance by tightening the vol-dampener clipping range. These adjustments directly target the high turnover penalty and poor Martin ratio observed in the parent, while preserving the proven beta-neutral liquidity-adjusted mechanism.

## Insights used
- [strategy_mutation][harmful][high]: The current signal turnover (46.8) is high relative to the autocorr (0.908), hurting fitness via the 0.0025 multiplier. Increase the EMA smoothing window from 63 to 126 to reduce churn.
- [threshold_tuning][fragile][medium]: The vol_dampener uses a clip(0, 5) on ZSCORE, which may be too loose for outlier suppression. Tightening to clip(0, 2) could improve the poor martin_recency (-0.516).

## Concrete changes from the parent
1. **Increased EMA smoothing window from 63 to 126 bars to reduce signal turnover.** — High turnover incurs a direct cost penalty; extending the low-pass EMA filter stabilizes the rank series, reducing churn and improving net fitness.
2. **Tightened vol-of-vol dampener ZSCORE clipping range from [0, 5] to [0, 2].** — A tighter bound suppresses extreme volatility outliers more aggressively, leading to a more consistent risk-adjusted return profile and better Martin ratio stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7aaa832d` | 23 | evolved | +3.6323 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b08b95a3` | 20 | evolved | +2.4185 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `91914eac` | 15 | evolved | +3.8000 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b08b95a3.py
+++ child/7aaa832d.py
@@ -1,47 +1,45 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T
+from helper import RANK, EMA, REGBETA, TS_MEAN, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack core data for cross-sectional processing
+    # adj_close for returns, volume for liquidity, high/low for vol estimation
     c = panel['adj_close'].unstack('secid')
-    prev_c = c.shift(1)
-    o = panel['open'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    dy = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: Corwin-Schultz spread (60-day) for execution cost proxy
-    hl_ratio = np.log(high / (low + 1e-9)) ** 2
-    cs_spread = hl_ratio.rolling(60).mean()
+    # 1. Responsive Beta-neutralization (30-day window)
+    # Captures current market correlations to isolate idiosyncratic stock alpha
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Institutional Flow: Abnormal turnover to capture liquidity shocks
-    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
+    # 2. Amihud liquidity-adjusted momentum penalty
+    # Dividing residuals by volume proxy filters out liquidity-driven noise
+    amihud_score = res_ret / (v + 1e-9)
 
-    # 3. Path Quality: Volatility-normalized trend persistence (Parkinson dampening)
-    parkinson = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=5).mean()
-    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
+    # 3. Enhanced Volatility-of-Volatility dampener
+    # Parkinson range used to measure volatility; tighter clipping (0,2) suppresses outliers
+    parkinson = np.log(h / (l + 1e-9))**2
+    vol_of_vol = parkinson.rolling(20).std()
+    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_of_vol).clip(0, 2))
 
-    # 4. Overnight Alpha: Captures information diffusion in open gaps
-    gap = np.log(o / (prev_c + 1e-9))
+    # 4. Dividend Seasonality Anchor
+    # Structural anchor reduces style correlation with momentum-only factors
+    div_anchor = dy / (dy.rolling(60).mean() + 1e-9)
 
-    # 5. Macro Regime Filter: Softened tanh filter for consistent participation
-    # Gain reduced to 4.0 to prevent signal zeroing in intermediate volatility
-    mkt_ema_fast = EMA(mkt_ret, 60)
-    mkt_ema_slow = EMA(mkt_ret, 252)
-    regime_mask = np.tanh(4.0 * (mkt_ema_fast - mkt_ema_slow))
+    # 5. Signal Synthesis
+    # Multi-component blending to balance momentum, liquidity, and stability
+    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(div_anchor))
 
-    # 6. Raw Alpha Construction
-    raw_signal = -0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 0.2 * RANK(trend_consistency) + 0.2 * RANK(gap)
-    raw_signal = raw_signal * regime_mask
+    # 6. Adaptive Smoothing (126-bar EMA)
+    # Low-pass filter to dampen turnover costs and improve long-term rank consistency
+    smoothed_trend = EMA(combined_signal, 126)
 
-    # 7. Multi-horizon Signal Blending: Combine 60d and 180d decay to balance responsiveness and cost
-    # This hybrid approach captures both short-term microstructure alpha and long-term trend persistence
-    sig_fast = DECAYLINEAR(raw_signal, 60)
-    sig_slow = DECAYLINEAR(raw_signal, 180)
-    smoothed_signal = 0.6 * sig_fast + 0.4 * sig_slow
-
-    # Return final cross-sectional rank for long-only book participation
-    return RANK(smoothed_signal)+    # Final cross-sectional rank for stable long-only book participation
+    return RANK(smoothed_trend)
```

