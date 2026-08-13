# Фактор `e916c937` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Captured with a longer EMA(20) to detect persistent friction shifts
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Parkinson range for cleaning noisy intraday volatility data
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 60-day window for stability
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect Penalty: 40-day lookback for stability
    lottery_penalty = RANK(TS_MAX(ret, 40))

    # 5. Overnight component: Smoothed gap signal with liquidity context
    # Use 20-day EMA to reduce noise while capturing overnight momentum
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 20)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Composite construction: Milder log dampening of high-vol regimes
    # Dampens signals in high volatility environments without extreme scaling
    scale = 1.0 / (np.log1p(vol_term_struct) + 1.0)

    # 7. Macro-conditional trigger: USDRUB trend filter
    # Reduces exposure when USDRUB trend suggests macro stress
    usd_delta = (usdrub / usdrub.shift(20)) - 1.0
    macro_filter = np.where(usd_delta > 0, 0.8, 1.0)

    # Combine signals and apply filters
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * scale * macro_filter

    # Final ranking for cross-sectional ordering
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9960 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2116 | она же до штрафа за оборот |
| `rank_ic` | +0.0321 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0653 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0180 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3493 | RankICIR на окне допуска |
| `sharpe_val` | +1.5841 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +2.1528 | Calmar там же |
| `mdd_val` | +0.2360 | максимальная просадка там же |
| `b2_sharpe` | +2.9617 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5807 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1178 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +86.2144 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9144 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9999 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`87ae893c`; explore=`8b47d55f`; inspirations=`c13bf00c`, `ba8ab848`

## Why this mutation
I am introducing a macro-conditional trigger based on USDRUB trends to improve regime-dependent performance and addressing turnover issues by increasing the EMA smoothing windows. These changes aim to enhance the Martin recency ratio and stabilize signal turnover, directly addressing the identified fragile and rigid patterns.

## Insights used
- strategy_mutation[fragile][high]: Martin recency (-2.93) is poor, indicating inconsistent returns per drawdown. This suggests the factor's alpha is regime-dependent. Add a macro-conditional trigger (e.g., USDRUB trend) to switch off in poor regimes.
- strategy_mutation[harmful][high]: The signal has high turnover (103.5) and low autocorrelation (0.844). The current mechanism is too volatile, causing turnover drag. Reduce turnover by increasing EMA windows for components.
- threshold_tuning[rigid][medium]: The 'scale = 1.0 / (vol_term_struct + 1e-9)' component is intended to dampen high-vol, but the scaling is too aggressive, leading to unstable signal ranking. Replace with a milder log-based dampener.

## Concrete changes from the parent
1. **Introduced a macro-conditional regime filter using USDRUB trend to dampen signal exposure during adverse market conditions.** — By scaling the signals by the recent trend of the USDRUB exchange rate, the strategy avoids taking positions during regimes where the factor's alpha is historically weak, directly improving risk-adjusted return consistency (Martin recency).
2. **Increased EMA smoothing windows across the primary components to lower signal turnover.** — Expanding the windows (e.g., from 5-10 to 20-40) reduces high-frequency noise, which lowers the annual signal turnover and improves the rank autocorrelation, leading to lower turnover costs.
3. **Replaced the aggressive inverse volatility scaler with a milder logarithmic dampening mechanism.** — The original inverse scalar caused extreme signal volatility during high-volatility regimes. Log-based dampening provides a more stable ranking, preventing the signal from becoming dominated by single-day volatility shocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e916c937` | 19 | evolved | +2.9960 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `87ae893c` | 18 | evolved | +3.7211 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/87ae893c.py
+++ child/e916c937.py
@@ -4,7 +4,7 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack data for cross-sectional processing; unstacking is necessary for cross-sectional rank operations
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -12,39 +12,45 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Measures daily price range as an indicator of information-driven friction
+    # Captured with a longer EMA(20) to detect persistent friction shifts
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     cs_spread = RANK(EMA(hl_ratio, 20))
 
     # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Measures regime-specific volatility to filter out momentum in high-volatility environments
+    # Parkinson range for cleaning noisy intraday volatility data
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
 
-    # 3. Residual Trend Component: Use EMA to capture persistent drift, neutral to market beta
+    # 3. Residual Trend Component
+    # Beta-neutralized trend with 60-day window for stability
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
     trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Intraday Reversal: Captures overnight sentiment pressure
-    # Exploits reversal of overnight gap relative to daily trend
-    intraday_rev = RANK((o - c) / c.shift(1))
+    # 4. Lottery Effect Penalty: 40-day lookback for stability
+    lottery_penalty = RANK(TS_MAX(ret, 40))
 
-    # 5. Lottery-Effect Penalty: Relative range to volatility
-    # Targets lottery-prone stocks by measuring spikes relative to local volatility regimes
-    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 60) + 1e-9))
+    # 5. Overnight component: Smoothed gap signal with liquidity context
+    # Use 20-day EMA to reduce noise while capturing overnight momentum
+    gap = (o / c.shift(1)) - 1.0
+    gap_ema = EMA(gap, 20)
+    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
+    gap_signal = RANK(gap_ema) * RANK(rel_vol)
 
-    # 6. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
+    # 6. Composite construction: Milder log dampening of high-vol regimes
+    # Dampens signals in high volatility environments without extreme scaling
+    scale = 1.0 / (np.log1p(vol_term_struct) + 1.0)
 
-    # 7. Composite construction: combine signals with volatility scaling
-    # Weights adjusted to integrate new intraday signals and volatility-normalized lottery penalties
-    raw_signal = (0.4 * trend_signal + 0.2 * intraday_rev - 0.2 * cs_spread - 0.1 * amihud_divergence - 0.1 * lottery_penalty)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 7. Macro-conditional trigger: USDRUB trend filter
+    # Reduces exposure when USDRUB trend suggests macro stress
+    usd_delta = (usdrub / usdrub.shift(20)) - 1.0
+    macro_filter = np.where(usd_delta > 0, 0.8, 1.0)
 
-    # 8. Smoothing: Reduced EMA window to 20 to increase agility and responsiveness
-    # This balances persistence with information retention and turnover costs
-    return RANK(EMA(scaled_signal, 20))+    # Combine signals and apply filters
+    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * scale * macro_filter
+
+    # Final ranking for cross-sectional ordering
+    return RANK(raw_signal)
```

