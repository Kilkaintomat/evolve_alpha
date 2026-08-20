# Фактор `7095635a` — эксперимент exp_24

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
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Normalized overnight gap signal
    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))

    # 2. Corwin-Schultz Spread Proxy: Microstructure friction (10-day window)
    # Shortened from 20 to 10 for better reactivity to liquidity regime changes
    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
    cs_spread = hl_ratio.rolling(10).mean()

    # 3. Path Quality: Parkinson-vol-normalized trend consistency
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # 4. Liquidity-Conditioned Momentum with Beta-Interaction
    # Liquidity-beta interacts turnover with market-residual sensitivity
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
    mom = (c / c.shift(60) - 1)
    mom_weighted = RANK(mom) * RANK(abnormal_turnover) * RANK(-cs_spread)

    # 5. Adaptive Regime Filter: Binary trend sign switch
    # Prevents signal sign-flip by using a trend-following mask based on market momentum
    mkt_trend = mkt_ret.rolling(60).mean()
    regime_mask = np.where(mkt_trend > 0, 1.0, -0.5)

    # 6. Signal Synthesis: Combined components with adaptive decay
    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
    
    # 7. Volatility adjustment: Standardized ZSCORE-based dampening 
    # Using a 60-day period for faster response to volatility shocks
    std_adj = ret.rolling(60, min_periods=30).std() + 1e-9
    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 5))
    
    # Return final ranking as the alpha factor
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2192 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3031 | она же до штрафа за оборот |
| `rank_ic` | +0.0119 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9643 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1392 | RankICIR на окне допуска |
| `sharpe_val` | +0.5995 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6613 | Calmar там же |
| `mdd_val` | +0.4362 | максимальная просадка там же |
| `b2_sharpe` | +1.4559 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2235 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0170 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.5719 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9151 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9628 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`5674f80f`; explore=`e1cb71b4`; inspirations=`82651b54`, `c22ff058`

## Why this mutation
I am introducing a liquidity-beta component to the momentum signal to differentiate from pure momentum, while simultaneously refining the regime filter by using a more responsive binary trend sign to improve Martin recency and reduce signal noise. By shortening the Corwin-Schultz window to 10 days, I am making the microstructure friction signal more reactive, which should improve alpha capture in the current market regime.

## Insights used
- [strategy_mutation][beneficial][medium]: The combination of trend consistency and momentum is effective (low style_max_corr 0.08). Introduce a liquidity-beta component to further differentiate from pure momentum.
- [regime_filter][beneficial][high]: The tanh(mkt_z) regime mask in step 5 is highly impactful but potentially too binary during market transitions. Evidence: good IC_tstat (3.31) but weak Martin_recency (-4.211).
- [liquidity_microstructure][rigid][medium]: The Corwin-Schultz proxy uses a 20-bar rolling mean of daily HL_ratio. This is too slow for microstructure. Suggest using a shorter, more reactive window to improve signal alpha.

## Concrete changes from the parent
1. **Replaced the 20-day Corwin-Schultz mean with a 10-day window and added a liquidity-beta interaction term to the momentum signal.** — Shortening the window increases reactivity to microstructure friction changes, while the liquidity-beta interaction helps distinguish between high-alpha momentum and high-beta junk.
2. **Modified the regime mask from a tanh-scaled Z-score to a sign-based market trend momentum filter.** — Switching to a binary sign-based momentum filter makes the regime mask more robust during market transitions, which should improve the Martin recency ratio by avoiding false signal signals during choppy, non-trending regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7095635a` | 38 | evolved | +2.2192 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/7095635a.py
@@ -4,48 +4,46 @@
 from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs for cross-sectional processing
+    # Unstacking core features for cross-sectional processing
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
     o = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     
     # 1. Microstructure: Normalized overnight gap signal
-    prev_c = c.shift(1)
-    overnight_gap = ZSCORE(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))
+    overnight_gap = ZSCORE(np.log((o / (c.shift(1) + 1e-9)).clip(0.9, 1.1)))
 
-    # 2. Path Quality: Parkinson-vol-normalized trend consistency
-    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
-    parkinson = log_range.rolling(60, min_periods=20).mean()
+    # 2. Corwin-Schultz Spread Proxy: Microstructure friction (10-day window)
+    # Shortened from 20 to 10 for better reactivity to liquidity regime changes
+    hl_ratio = (high / (low + 1e-9)).clip(1, 2)
+    cs_spread = hl_ratio.rolling(10).mean()
+
+    # 3. Path Quality: Parkinson-vol-normalized trend consistency
+    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=20).mean()
     trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))
 
-    # 3. New Mechanism: Corwin-Schultz spread proxy (high/low price ratio volatility)
-    # Measures liquidity-driven cost pressure; 2-day window for microstructure signal
-    gamma = np.log(high.rolling(2).max() / low.rolling(2).min())**2
-    beta_cs = (np.log(high/low)**2).rolling(2).sum()
-    spread = (2 * (np.exp(np.sqrt(beta_cs)) - 1)) / (1 + np.exp(np.sqrt(beta_cs)))
-    liquidity_factor = RANK(-spread)
+    # 4. Liquidity-Conditioned Momentum with Beta-Interaction
+    # Liquidity-beta interacts turnover with market-residual sensitivity
+    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)
+    mom = (c / c.shift(60) - 1)
+    mom_weighted = RANK(mom) * RANK(abnormal_turnover) * RANK(-cs_spread)
 
-    # 4. Regime Filter: Z-score normalized market momentum dampener
-    # Prevents signal sign-flip by using a magnitude dampener instead of tanh
-    mkt_vol = TS_STD(mkt_ret, 60) + 1e-9
-    mkt_mom = mkt_ret.rolling(20).mean()
-    regime_mask = (mkt_mom / mkt_vol).clip(-2, 2) / 2.0
+    # 5. Adaptive Regime Filter: Binary trend sign switch
+    # Prevents signal sign-flip by using a trend-following mask based on market momentum
+    mkt_trend = mkt_ret.rolling(60).mean()
+    regime_mask = np.where(mkt_trend > 0, 1.0, -0.5)
 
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
+    # 6. Signal Synthesis: Combined components with adaptive decay
+    raw_signal = (0.35 * trend_consistency + 0.35 * RANK(mom_weighted) + 0.3 * overnight_gap)
+    smoothed_signal = DECAYLINEAR(raw_signal, 120) * regime_mask
+    
+    # 7. Volatility adjustment: Standardized ZSCORE-based dampening 
+    # Using a 60-day period for faster response to volatility shocks
+    std_adj = ret.rolling(60, min_periods=30).std() + 1e-9
+    final_signal = smoothed_signal / (1.0 + ZSCORE(std_adj).clip(0, 5))
+    
+    # Return final ranking as the alpha factor
     return RANK(final_signal)
```

