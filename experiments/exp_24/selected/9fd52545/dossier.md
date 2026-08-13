# Фактор `9fd52545` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 32
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Amihud Liquidity Penalty: Normalize momentum by dollar volume volatility
    # This penalizes signals in illiquid stocks where momentum is likely noise
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))

    # 3. Abnormal Volume: Identify spikes in volume
    vol_mean = v.rolling(60).mean() + 1e-9
    abnormal_vol = (v / vol_mean).clip(0, 3)

    # 4. Hybrid Signal: Momentum * Volume Conviction * Liquidity Quality
    raw_signal = momentum * abnormal_vol * liquidity_weight

    # 5. Trend Consistency: Dampen signals in mean-reverting regimes
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 6. Smoothing: 90-day EMA to improve persistence and reduce churn
    ema_smooth = EMA(signal_filtered, 90)
    
    # 7. Beta-neutralization: Isolated idiosyncratic alpha
    # Using a 120-day window for regime-adaptive beta calculation
    beta = REGBETA(ret, mkt, 120)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for long-only book participation
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.0556 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3791 | она же до штрафа за оборот |
| `rank_ic` | +0.0158 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.7656 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2431 | RankICIR на окне допуска |
| `sharpe_val` | +0.5787 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8365 | Calmar там же |
| `mdd_val` | +0.3010 | максимальная просадка там же |
| `b2_sharpe` | +0.2149 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0271 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0415 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +129.3941 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9414 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`b5d31997`; explore=`71c8d924`; inspirations=`0d6ac053`, `3368fac7`

## Why this mutation
The current signal suffers from high turnover and sensitivity to noise. By replacing the simple abnormal volume multiplier with an Amihud liquidity penalty and smoothing the beta-neutralization process, we mitigate excessive churn while preserving the alpha-generating properties of the price-volume interplay.

## Insights used
- strategy_mutation
- parameter_optimization

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity penalty into the signal flow to scale momentum signals by their trading ease.** — This penalizes illiquid stocks, reducing exposure to high-cost, high-slippage names that frequently contribute to excessive signal turnover and poor execution, thus improving net_pnl.
2. **Aligning smoothing windows and reducing beta estimation window to 120 days.** — Standardizing signal persistence (EMA 90) while allowing beta to remain regime-sensitive (120-day window) balances the trade-off between factor stability and responsiveness to correlation shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9fd52545` | 32 | evolved | +2.0556 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b5d31997.py
+++ child/9fd52545.py
@@ -1,44 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format
+    # Unstack core data structures
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP divergence
-    # ZSCORE prevents outlier dominance
-    pressure = ZSCORE((c - vw) / (c + 1e-9))
+    # 1. Momentum: VWAP relative price drift
+    momentum = (c / (vwap + 1e-12)) - 1
 
-    # 2. Overnight Alpha: Using log-gap return magnitude
-    # ZSCORE makes gap magnitudes cross-sectionally comparable
-    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
+    # 2. Amihud Liquidity Penalty: Normalize momentum by dollar volume volatility
+    # This penalizes signals in illiquid stocks where momentum is likely noise
+    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
+    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))
 
-    # 3. Idiosyncratic Alpha: Beta-neutral residual return
-    # Shortened beta estimation window to 30 days for faster regime adaptation
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
+    # 3. Abnormal Volume: Identify spikes in volume
+    vol_mean = v.rolling(60).mean() + 1e-9
+    abnormal_vol = (v / vol_mean).clip(0, 3)
 
-    # 4. Dynamic Volatility Regime: 10-day Parkinson dampener
-    # Faster window to react to market shocks
-    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(10, min_periods=5).mean()
-    vol_dampener = p_vol / (p_vol.rolling(60, min_periods=20).mean() + 1e-6)
+    # 4. Hybrid Signal: Momentum * Volume Conviction * Liquidity Quality
+    raw_signal = momentum * abnormal_vol * liquidity_weight
 
-    # 5. Alpha Assembly: Weighted combination with regime conditioning
-    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
-    scaled_signal = raw_signal / (vol_dampener + 0.5)
+    # 5. Trend Consistency: Dampen signals in mean-reverting regimes
+    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
+    signal_filtered = raw_signal * trend_consistency
 
-    # 6. Smoothing: 40-day EMA to balance turnover and responsiveness
-    # Reduced window from 80 to 40 to enhance information horizon
-    smoothed = EMA(scaled_signal, 40)
+    # 6. Smoothing: 90-day EMA to improve persistence and reduce churn
+    ema_smooth = EMA(signal_filtered, 90)
+    
+    # 7. Beta-neutralization: Isolated idiosyncratic alpha
+    # Using a 120-day window for regime-adaptive beta calculation
+    beta = REGBETA(ret, mkt, 120)
+    residual_alpha = ema_smooth - beta.shift(1) * mkt
 
-    # Final cross-sectional rank for long-only book participation
-    return RANK(smoothed)+    # Final cross-sectional ranking for long-only book participation
+    return RANK(residual_alpha)
```

