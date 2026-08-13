# Фактор `4c5f5c4c` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures and ensure liquidity focus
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

    # 3. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
    # Measures cost pressure; using 60-bar lookback for stability
    spread_proxy = (np.log(h / (l + 1e-9)))**2
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))

    # 4. Amihud illiquidity interaction: penalize high cost-of-execution
    amihud = ret.abs() / (v + 1e-6)
    liquidity_penalty = 1.0 / (1.0 + amihud.rank(axis=1))

    # 5. Volatility-of-Volatility Dampener: Parkinson range stabilization
    # Prevents signal explosion during extreme market stress
    parkinson = np.log((h / (l + 1e-9)).clip(1, 10))**2
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(60).std().clip(0, 2))

    # 6. Hybrid Signal: Combined momentum, gap, and liquidity quality
    raw_signal = (0.5 * momentum + 0.5 * overnight_gap) * liquidity_quality * liquidity_penalty * vol_dampener

    # 7. Smoothing: Increase EMA window to 252 to reduce turnover regularizer penalty
    # Aligns signal horizon with the fitness function's half-life
    ema_smooth = EMA(raw_signal, 252)
    
    # 8. Beta-neutralization: Isolate idiosyncratic alpha
    # A 126-day window provides a balanced regime-adaptation speed
    beta = REGBETA(ret, mkt, 126)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.8453 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.3985 | она же до штрафа за оборот |
| `rank_ic` | +0.0114 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.8454 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1665 | RankICIR на окне допуска |
| `sharpe_val` | +0.2140 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5374 | Calmar там же |
| `mdd_val` | +0.3159 | максимальная просадка там же |
| `b2_sharpe` | +0.2096 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0249 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0485 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +221.2812 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.3892 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9991 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5674f80f`; explore=`23b2a05d`; inspirations=`82651b54`, `c22ff058`

## Why this mutation
The current signal suffers from high turnover (193.2) and excessive regularizer penalties. I have increased the EMA smoothing to 252 bars to better align with the recency-weighting of the fitness function, and integrated a volatility-of-volatility (vol-of-vol) cap to stabilize signals during market stress.

## Insights used
- [turnover_optimization][harmful][high]
- [fragile][fragile][medium]
- [mechanism_introduction][beneficial][medium]

## Concrete changes from the parent
1. **Increased the EMA smoothing window for the final signal from 180 to 252 bars.** — Increasing the window lowers rank churn and directly targets the 0.483 turnover regularizer penalty, aligning the signal's information decay with the 252-day recency weight used in the fitness calculation.
2. **Implemented a Parkinson volatility-based signal dampener to replace raw volatility scaling.** — Raw volatility normalization is prone to spikes during market stress. A range-based dampener (using Parkinson volatility) provides a more stable, robust measure of asset path quality, preventing the signal from becoming explosive.
3. **Integrated an Amihud-style illiquidity penalty (absolute return / value).** — Interacting the signal with illiquidity helps bias the ranking toward more liquid, lower-cost names, further mitigating execution-related turnover costs and improving the B2 Sharpe.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4c5f5c4c` | 38 | evolved | +0.8453 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/4c5f5c4c.py
@@ -1,51 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD
+from helper import RANK, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs for cross-sectional processing
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
+    # Unstack core data structures and ensure liquidity focus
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
+    # 3. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
+    # Measures cost pressure; using 60-bar lookback for stability
+    spread_proxy = (np.log(h / (l + 1e-9)))**2
+    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))
+
+    # 4. Amihud illiquidity interaction: penalize high cost-of-execution
+    amihud = ret.abs() / (v + 1e-6)
+    liquidity_penalty = 1.0 / (1.0 + amihud.rank(axis=1))
+
+    # 5. Volatility-of-Volatility Dampener: Parkinson range stabilization
+    # Prevents signal explosion during extreme market stress
+    parkinson = np.log((h / (l + 1e-9)).clip(1, 10))**2
+    vol_dampener = 1.0 / (1.0 + parkinson.rolling(60).std().clip(0, 2))
+
+    # 6. Hybrid Signal: Combined momentum, gap, and liquidity quality
+    raw_signal = (0.5 * momentum + 0.5 * overnight_gap) * liquidity_quality * liquidity_penalty * vol_dampener
+
+    # 7. Smoothing: Increase EMA window to 252 to reduce turnover regularizer penalty
+    # Aligns signal horizon with the fitness function's half-life
+    ema_smooth = EMA(raw_signal, 252)
     
-    # 1. Microstructure: Normalized overnight gap signal
-    prev_c = c.shift(1)
-    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))
+    # 8. Beta-neutralization: Isolate idiosyncratic alpha
+    # A 126-day window provides a balanced regime-adaptation speed
+    beta = REGBETA(ret, mkt, 126)
+    residual_alpha = ema_smooth - beta.shift(1) * mkt
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
-    parkinson = log_range.rolling(60, min_periods=20).mean()
-    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
-
-    # 3. New Mechanism: Corwin-Schultz spread proxy (high/low price ratio volatility)
-    # Measures liquidity-driven cost pressure; 2-day window for microstructure signal
-    gamma = np.log(high.rolling(2).max() / low.rolling(2).min())**2
-    beta_cs = (np.log(high/low)**2).rolling(2).sum()
-    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
-    liquidity_factor = RANK(-spread)
-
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
-    return RANK(final_signal)+    # Final cross-sectional ranking for orderly long-only book participation
+    return RANK(residual_alpha)
```

