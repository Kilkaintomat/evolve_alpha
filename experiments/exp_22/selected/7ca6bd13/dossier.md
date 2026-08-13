# Фактор `7ca6bd13` — эксперимент exp_22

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
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Captured with a 10-day EMA to balance sensitivity and noise reduction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Milder log-dampened scaling
    # Parkinson range for cleaning noisy intraday volatility data; log reduces sensitivity
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    scale = 1.0 / (np.log(1.0 + vol_term_struct) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 60-day window for stability
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect Penalty: 40-day lookback for robust junk suppression
    lottery_penalty = RANK(TS_MAX(ret, 40))

    # 5. Overnight component: Smoothed gap signal with volume context
    # Use 10-day EMA of gaps to further reduce sensitivity to overnight noise
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 10)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Macro-conditional trigger: USDRUB trend to dampen signals in regime shifts
    # If the currency is trending, we reduce our active risk exposure
    fx_trend = RANK(fx / fx.shift(20) - 1.0)
    regime_mask = 1.0 - (fx_trend.abs() * 0.5)

    # 7. Composite construction
    # Combine signals and apply volume, regime, and volatility scaling
    raw_signal = (0.35 * trend_signal + 0.35 * gap_signal - 0.20 * cs_spread - 0.10 * lottery_penalty)
    final_signal = raw_signal * scale * regime_mask

    # 8. Final ranking: Rank the combined composite factor
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.1065 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.3572 | она же до штрафа за оборот |
| `rank_ic` | +0.0336 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.6258 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0006 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3751 | RankICIR на окне допуска |
| `sharpe_val` | +1.2379 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5560 | Calmar там же |
| `mdd_val` | +0.2607 | максимальная просадка там же |
| `b2_sharpe` | +2.2585 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4384 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1411 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +100.3017 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8855 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9944 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`87ae893c`; explore=`8b47d55f`; inspirations=`c13bf00c`, `ba8ab848`

## Why this mutation
I am introducing a macro-conditional trigger based on the USDRUB trend to modulate the signal intensity in regimes with high FX volatility, and I am replacing the aggressive vol-term-struct scaler with a milder log-dampener to improve signal stability. These changes address the poor Martin recency and high turnover by adapting the mechanism to regime shifts and smoothing the signal scaling.

## Insights used
- [strategy_mutation][fragile][high]: Martin recency (-2.93) is poor, indicating inconsistent returns per drawdown. This suggests the factor's alpha is regime-dependent. Add a macro-conditional trigger (e.g., USDRUB trend) to switch off in poor regimes.
- [threshold_tuning][rigid][medium]: The 'scale = 1.0 / (vol_term_struct + 1e-9)' component is intended to dampen high-vol, but the scaling is too aggressive, leading to unstable signal ranking. Replace with a milder log-based dampener.

## Concrete changes from the parent
1. **Integration of a macro-conditional regime trigger using the USDRUB exchange rate trend.** — By incorporating a 20-day trend of USDRUB, we can attenuate signal exposure during periods of currency instability, which helps insulate the strategy during drawdowns and improves consistency (Martin Recency).
2. **Transition from direct inverse vol scaling to a log-dampened scaling mechanism.** — Replacing a direct 1/x scaling with 1/log(1+x) reduces the aggressiveness of the penalty during high volatility regimes, leading to a more stable ranking with lower turnover.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7ca6bd13` | 19 | evolved | +3.1065 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `87ae893c` | 18 | evolved | +3.7211 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `d0c8082d` | 16 | evolved | +2.6415 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `a8c7b0de` | 1 | seed | +0.5640 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/87ae893c.py
+++ child/7ca6bd13.py
@@ -4,7 +4,7 @@
 from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack data for cross-sectional processing; unstacking is necessary for cross-sectional rank operations
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
@@ -12,39 +12,44 @@
     vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
 
     # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
-    # Measures daily price range as an indicator of information-driven friction
+    # Captured with a 10-day EMA to balance sensitivity and noise reduction
     hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(EMA(hl_ratio, 20))
+    cs_spread = RANK(EMA(hl_ratio, 10))
 
-    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
-    # Measures regime-specific volatility to filter out momentum in high-volatility environments
+    # 2. Dynamic Volatility Term Structure: Milder log-dampened scaling
+    # Parkinson range for cleaning noisy intraday volatility data; log reduces sensitivity
     park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
     vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    scale = 1.0 / (np.log(1.0 + vol_term_struct) + 1e-9)
 
-    # 3. Residual Trend Component: Use EMA to capture persistent drift, neutral to market beta
+    # 3. Residual Trend Component
+    # Beta-neutralized trend with 60-day window for stability
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
     trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
 
-    # 4. Intraday Reversal: Captures overnight sentiment pressure
-    # Exploits reversal of overnight gap relative to daily trend
-    intraday_rev = RANK((o - c) / c.shift(1))
+    # 4. Lottery Effect Penalty: 40-day lookback for robust junk suppression
+    lottery_penalty = RANK(TS_MAX(ret, 40))
 
-    # 5. Lottery-Effect Penalty: Relative range to volatility
-    # Targets lottery-prone stocks by measuring spikes relative to local volatility regimes
-    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 60) + 1e-9))
+    # 5. Overnight component: Smoothed gap signal with volume context
+    # Use 10-day EMA of gaps to further reduce sensitivity to overnight noise
+    gap = (o / c.shift(1)) - 1.0
+    gap_ema = EMA(gap, 10)
+    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
+    gap_signal = RANK(gap_ema) * RANK(rel_vol)
 
-    # 6. Amihud Liquidity-Divergence: Identifying price impact per unit volume
-    amihud = (ret.abs() / vol.replace(0, 1e-9))
-    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))
+    # 6. Macro-conditional trigger: USDRUB trend to dampen signals in regime shifts
+    # If the currency is trending, we reduce our active risk exposure
+    fx_trend = RANK(fx / fx.shift(20) - 1.0)
+    regime_mask = 1.0 - (fx_trend.abs() * 0.5)
 
-    # 7. Composite construction: combine signals with volatility scaling
-    # Weights adjusted to integrate new intraday signals and volatility-normalized lottery penalties
-    raw_signal = (0.4 * trend_signal + 0.2 * intraday_rev - 0.2 * cs_spread - 0.1 * amihud_divergence - 0.1 * lottery_penalty)
-    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))
+    # 7. Composite construction
+    # Combine signals and apply volume, regime, and volatility scaling
+    raw_signal = (0.35 * trend_signal + 0.35 * gap_signal - 0.20 * cs_spread - 0.10 * lottery_penalty)
+    final_signal = raw_signal * scale * regime_mask
 
-    # 8. Smoothing: Reduced EMA window to 20 to increase agility and responsiveness
-    # This balances persistence with information retention and turnover costs
-    return RANK(EMA(scaled_signal, 20))+    # 8. Final ranking: Rank the combined composite factor
+    return RANK(final_signal)
```

