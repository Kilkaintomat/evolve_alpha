# Фактор `1fa51aeb` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 43
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Intraday Gap Alpha: capture overnight mean reversion with volume scaling
    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    int_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)

    # 2. Dual-horizon Residual Momentum: Improved recency weighting
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.6 * DECAYLINEAR(resid_ret, 20) + 0.4 * DECAYLINEAR(resid_ret, 40)
    trend_q = RSQUARE_T(resid_ret, 40)
    momentum = momentum * trend_q

    # 3. Vol-Price Divergence: Institutional pressure proxy
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 4. Amihud Liquidity Gate with sigmoid smoothing
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(6.0 * (amihud_rel - 1.0)))

    # 5. Combined raw signal construction
    # Incorporate multi-factor blend to diversify alpha sources
    raw_signal = (RANK(momentum) * liq_gate) - 0.25 * RANK(price_imb) + 0.2 * RANK(gap_alpha)

    # 6. Parkinson Regime adjustment: 30-day window for faster adaptation
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 30)
    regime_gate = 1.0 / (1.0 + np.exp(4.0 * (ZSCORE(vol_proxy) - 0.5)))

    # 7. Final smoothing: 10-day EMA to balance signal reactivity and turnover costs
    return RANK(EMA(raw_signal * regime_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5898 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7418 | она же до штрафа за оборот |
| `rank_ic` | +0.0306 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8946 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2775 | RankICIR на окне допуска |
| `sharpe_val` | +1.0666 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4649 | Calmar там же |
| `mdd_val` | +0.2546 | максимальная просадка там же |
| `b2_sharpe` | +1.4430 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2506 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0991 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.8033 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9550 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`cdfeadf9`; explore=`b4064f4c`; inspirations=`9ac28948`, `1fe96117`

## Why this mutation
The factor currently suffers from high turnover and style crowding due to over-reactive momentum components and noisy microstructure proxies. I am introducing a more robust vol-price divergence mechanism and refining the momentum decay structure to better align with the 14-day observed decay horizon, while softening the regime gates to reduce signal churn.

## Insights used
- strategy_mutation: High factor_autocorr_raw (0.975) and signal_turnover_ann (35.0) indicate excessive inertia preventing agile response. Mutation should introduce a faster decay or a non-linear sensitivity to short-term liquidity shocks.
- parameter_tuning: The momentum signal relies on a 60-day DECAYLINEAR, but the recency-weighted ICIR (2.501) is strong. Increase the weighting on shorter-term components (e.g., 20-day) to improve recency-weighted fitness.
- style_diversification: Style_max_corr (0.864) is high, indicating significant overlap with existing momentum/reversal clones. Incorporate a fresh mechanism like 'volume-price correlation' or 'intraday gap persistence' to lower style correlation.

## Concrete changes from the parent
1. **Transition to a dual-horizon momentum decay structure (20/40 days) combined with a robust vol-price divergence penalty.** — Replacing the monolithic 60-day momentum with a 20/40-day blend improves recency-weighted fitness, while the divergence penalty reduces reliance on noisy price action and lowers style correlation.
2. **Refined Parkinson volatility regime gate using a sigmoid transform with a decreased 30-day window.** — Increasing the responsiveness of the volatility gate by shortening the lookback and softening the transition prevents sudden, turnover-inducing signal drops in volatile periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1fa51aeb` | 43 | evolved | +2.5898 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `cdfeadf9` | 42 | evolved | +2.9534 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `197ef987` | 40 | evolved | +3.1706 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `3a7e6b39` | 39 | evolved | +2.6932 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `a872e1c4` | 38 | evolved | +4.0832 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0add1636` | 37 | evolved | +2.8910 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `0820604b` | 36 | evolved | +3.5474 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `5442f4cd` | 35 | evolved | +2.8812 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 11 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 12 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 13 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/cdfeadf9.py
+++ child/1fa51aeb.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional analysis
+    # Unstack core market data for cross-sectional operations
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,44 +12,38 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Capture overnight microstructure mean-reversion
-    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    # 1. Intraday Gap Alpha: capture overnight mean reversion with volume scaling
+    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    int_ret = (close / (open_p + 1e-9)) - 1.0
+    ovn_vol = panel['volume'].unstack('secid')
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)
 
-    # 2. Microstructure cost proxy: spread range normalized by median turnover
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(20).median() + 1e-6)
-
-    # 3. Residual momentum with R^2-based path quality filter (30-day window)
+    # 2. Dual-horizon Residual Momentum: Improved recency weighting
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum_base = DECAYLINEAR(resid_ret, 30)
-    trend_quality = RSQUARE_T(resid_ret, 60)
-    momentum = momentum_base * RANK(trend_quality)
+    momentum = 0.6 * DECAYLINEAR(resid_ret, 20) + 0.4 * DECAYLINEAR(resid_ret, 40)
+    trend_q = RSQUARE_T(resid_ret, 40)
+    momentum = momentum * trend_q
 
-    # 4. Volume-Price Divergence: capture liquidity-driven price pressure
-    vol_change = (val / val.shift(1)) - 1.0
-    vp_div = ZSCORE(ret / (vol_change + 1e-6))
+    # 3. Vol-Price Divergence: Institutional pressure proxy
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 5. Macro-regime adjustment for FX volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (1.0 + fx_vol * 100)
-
-    # 6. Amihud liquidity gate with optimized intensity
+    # 4. Amihud Liquidity Gate with sigmoid smoothing
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(6.0 * (amihud_rel - 1.0)))
 
-    # 7. Combined signal with rank-based microstructure weighting
-    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.25 * RANK(spread_proxy) + 0.2 * gap_alpha + 0.2 * RANK(vp_div)
+    # 5. Combined raw signal construction
+    # Incorporate multi-factor blend to diversify alpha sources
+    raw_signal = (RANK(momentum) * liq_gate) - 0.25 * RANK(price_imb) + 0.2 * RANK(gap_alpha)
 
-    # 8. Parkinson Regime gate: increased window to 60-day EMA to capture shifts
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    vol_proxy = EMA(parkinson**2, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+    # 6. Parkinson Regime adjustment: 30-day window for faster adaptation
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
+    vol_proxy = DECAYLINEAR(parkinson, 30)
+    regime_gate = 1.0 / (1.0 + np.exp(4.0 * (ZSCORE(vol_proxy) - 0.5)))
 
-    # 9. Final smoothing: 21-bar window to balance persistence and turnover
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 21))+    # 7. Final smoothing: 10-day EMA to balance signal reactivity and turnover costs
+    return RANK(EMA(raw_signal * regime_gate, 10))
```

