# Фактор `e921859b` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Overnight Gap: capture microstructure inefficiency
    overnight_gap = np.log(o / (c_prev + 1e-9))

    # 3. Amihud Illiquidity: capture cost-of-execution anomaly
    # Absolute daily return / volume identifies stocks where price is sensitive to trade size
    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()
    
    # 4. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
    spread_proxy = (np.log(h / l + 1e-9))**2
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(20).mean().rank(axis=1))

    # 5. Hybrid Signal: combine alpha sources with liquidity constraints
    # Amihud factor acts as a denominator-like reduction for high-impact names
    raw_signal = (0.4 * momentum + 0.3 * overnight_gap) * liquidity_quality / (1.0 + RANK(amihud))

    # 6. Smoothing: Increase EMA window to 360 bars to dramatically reduce turnover regularizer penalty
    ema_smooth = EMA(raw_signal, 360)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha using a 126-bar window to balance lag and stability
    beta = REGBETA(ret, mkt, 126)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1463 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6203 | она же до штрафа за оборот |
| `rank_ic` | +0.0198 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8912 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2469 | RankICIR на окне допуска |
| `sharpe_val` | +0.7170 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1673 | Calmar там же |
| `mdd_val` | +0.2373 | максимальная просадка там же |
| `b2_sharpe` | +0.4177 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0609 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0509 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +189.5836 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8276 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9992 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`5674f80f`; explore=`23b2a05d`; inspirations=`82651b54`, `83dd1329`

## Why this mutation
I have stabilized the turnover by significantly extending the EMA smoothing window to 360 bars and incorporated a daily liquidity-interaction term (Amihud-based) to refine the cross-sectional ranking. These changes directly address the identified high-turnover penalty while maintaining the microstructure-based alpha that historically improved the PnL.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_introduction][beneficial][medium]

## Concrete changes from the parent
1. **Increased signal smoothing horizon using EMA with a 360-bar window to reduce rank churn.** — High turnover metrics (193.2) were severely penalizing the total fitness; a longer EMA window acts as a low-pass filter to prioritize persistent signals over noise.
2. **Integrated an Amihud illiquidity interaction term into the raw signal calculation.** — Amihud captures cost-of-execution risk. By scaling the signal by (1 + Amihud), we penalize stocks with high price impact for their size, favoring more efficient execution candidates.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e921859b` | 38 | evolved | +2.1463 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5674f80f` | 37 | evolved | +1.7151 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3ce8b796` | 36 | evolved | +2.1875 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `628f8741` | 35 | evolved | +1.9817 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e083dec7` | 31 | evolved | +1.9389 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `69e21568` | 22 | evolved | +2.8005 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `6ec6ba8e` | 21 | evolved | +2.8258 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `d662eb15` | 19 | evolved | +3.1278 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5674f80f.py
+++ child/e921859b.py
@@ -1,51 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Core data unstacking
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
+    c_prev = c.shift(1)
+    v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
+    # 1. Momentum: VWAP relative price drift
+    momentum = (c / (vwap + 1e-12)) - 1
+
+    # 2. Overnight Gap: capture microstructure inefficiency
+    overnight_gap = np.log(o / (c_prev + 1e-9))
+
+    # 3. Amihud Illiquidity: capture cost-of-execution anomaly
+    # Absolute daily return / volume identifies stocks where price is sensitive to trade size
+    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()
     
-    # 1. Microstructure: Normalized overnight gap signal
-    prev_c = c.shift(1)
-    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))
+    # 4. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
+    spread_proxy = (np.log(h / l + 1e-9))**2
+    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(20).mean().rank(axis=1))
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
-    parkinson = log_range.rolling(60, min_periods=20).mean()
-    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
+    # 5. Hybrid Signal: combine alpha sources with liquidity constraints
+    # Amihud factor acts as a denominator-like reduction for high-impact names
+    raw_signal = (0.4 * momentum + 0.3 * overnight_gap) * liquidity_quality / (1.0 + RANK(amihud))
 
-    # 3. New Mechanism: Corwin-Schultz spread proxy (high/low price ratio volatility)
-    # Measures liquidity-driven cost pressure; 2-day window for microstructure signal
-    gamma = np.log(high.rolling(2).max() / low.rolling(2).min())**2
-    beta_cs = (np.log(high/low)**2).rolling(2).sum()
-    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
-    liquidity_factor = RANK(-spread)
+    # 6. Smoothing: Increase EMA window to 360 bars to dramatically reduce turnover regularizer penalty
+    ema_smooth = EMA(raw_signal, 360)
+    
+    # 7. Beta-neutralization: Isolate idiosyncratic alpha using a 126-bar window to balance lag and stability
+    beta = REGBETA(ret, mkt, 126)
+    residual_alpha = ema_smooth - beta.shift(1) * mkt
 
-    # 4. Regime Filter: Z-score normalized market momentum dampener
-    # Prevents signal sign-flip by using a magnitude dampener instead of tanh
-    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    mkt_mom = mkt_ret.rolling(20).mean()
-    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2) / 2.0
-
-    # 5. Signal Synthesis: Combined trend, gap, and liquidity components
-    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * liquidity_factor)
-
-    # 6. Recursive Smoothing: Increased windows to 252/504 to reduce turnover
-    # This aligns the internal horizon with the primary fitness recency weight
-    smoothed_signal = (0.5 * DECAYLINEAR(raw_signal, 252) + 0.5 * DECAYLINEAR(raw_signal, 504)) * regime_mask
-
-    # 7. Final Tail-Risk Management: 60-day vol adjust
-    # Protects against holding high-volatility, low-liquidity stocks
-    std_adj = ret.rolling(60, min_periods=20).std() + 1e-9
-    final_signal = smoothed_signal / std_adj
-
-    # Cross-sectional rank return for long-only book participation
-    return RANK(final_signal)+    # Final cross-sectional ranking
+    return RANK(residual_alpha)
```

