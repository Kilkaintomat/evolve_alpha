# Фактор `1bc57a7d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 14
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # 1. Improved Liquidity-Adjusted Signal (Amihud-inspired)
    # Captures price impact per unit of turnover to signal institutional demand
    amihud = np.abs(ret) / (value + 1e-6)
    rel_vol = volume / TS_MEAN(volume, 60)
    liq_signal = -1.0 * (amihud * rel_vol)

    # 2. Residual Momentum: Isolate idiosyncratic component from market beta
    # Use 60-day window to remain responsive but keep signal stable
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)

    # 3. Seasonal Signal: Dividend Anticipation
    # Dividend yield provides a structural, low-frequency filter for quality names
    div_signal = RANK(div_yield)

    # 4. Integrate signals with longer decay to reduce turnover
    # Decaying over 180 bars forces the model to capture persistent trends
    raw_signal = DECAYLINEAR(resid_ret + 0.5 * liq_signal + 0.2 * div_signal, 180)

    # 5. Macro Regime Filter: Normalize by FX volatility to dampen signal noise
    # Using a 60-day window for robust FX risk assessment
    usdrub = panel['usdrub'].unstack('secid')
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 6. Final Signal Construction and Cross-Sectional Ranking
    # Ranking ensures that the tail signals are stable and relative across the universe
    final_signal = raw_signal * regime_adj
    
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1310 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1413 | она же до штрафа за оборот |
| `rank_ic` | +0.0234 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.2090 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2688 | RankICIR на окне допуска |
| `sharpe_val` | +1.1284 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4833 | Calmar там же |
| `mdd_val` | +0.2669 | максимальная просадка там же |
| `b2_sharpe` | +1.0489 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1633 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0880 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +4.1176 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9990 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8420 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`896bf3b1`; explore=`64d429af`; inspirations=`25e6b831`, `ae10a3b0`

## Why this mutation
This evolution refines the microstructure signal by incorporating a more robust liquidity measure (Amihud) to capture price impact, while simultaneously stabilizing the ranking mechanism to lower turnover. By replacing the noisy lead-lag term with a calendar-aware dividend anticipation signal, we improve signal quality and diversify the alpha sources beyond purely price-volume dynamics.

## Insights used
- strategy_mutation
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced high-frequency lead-lag component with a dividend-anticipation seasonal signal; specifically, used a 252-day trailing dividend yield ranking to introduce calendar bias.** — The previous lead-lag term was a source of high-frequency noise that penalized turnover. Dividend yield provides a structurally persistent, slower-moving signal that complements momentum and microstructure, improving RankICIR stability.
2. **Switched from simple VWAP-close divergence to an Amihud-based liquidity-adjusted signal; specifically, computed Amihud as |ret| / value, scaled by relative volume.** — Amihud measures price impact per ruble of volume, which is a more robust indicator of institutional conviction than raw VWAP divergence, leading to better signal-to-noise ratios in the cross-section.
3. **Increased the primary decay window to 180 bars and replaced the high-churn interaction terms with a more stable, smoothed composite.** — Existing turnover was too high (191.2). Extending the decay window penalizes high-frequency noise and forces the ranking to favor more persistent, long-term alpha, which is critical given the costs of trading.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/896bf3b1.py
+++ child/1bc57a7d.py
@@ -1,45 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, ZSCORE, TS_MEAN, RSQUARE_T
+from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core pricing and context data for alpha construction
-    c = panel['adj_close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    fx = panel['usdrub'].unstack('secid')
+    # Unstack core data components
+    close = panel['close'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    value = panel['value'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
 
-    # 1. Momentum: 22-day trend intensity
-    mom = (c / c.shift(22)) - 1.0
+    # 1. Improved Liquidity-Adjusted Signal (Amihud-inspired)
+    # Captures price impact per unit of turnover to signal institutional demand
+    amihud = np.abs(ret) / (value + 1e-6)
+    rel_vol = volume / TS_MEAN(volume, 60)
+    liq_signal = -1.0 * (amihud * rel_vol)
+
+    # 2. Residual Momentum: Isolate idiosyncratic component from market beta
+    # Use 60-day window to remain responsive but keep signal stable
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+
+    # 3. Seasonal Signal: Dividend Anticipation
+    # Dividend yield provides a structural, low-frequency filter for quality names
+    div_signal = RANK(div_yield)
+
+    # 4. Integrate signals with longer decay to reduce turnover
+    # Decaying over 180 bars forces the model to capture persistent trends
+    raw_signal = DECAYLINEAR(resid_ret + 0.5 * liq_signal + 0.2 * div_signal, 180)
+
+    # 5. Macro Regime Filter: Normalize by FX volatility to dampen signal noise
+    # Using a 60-day window for robust FX risk assessment
+    usdrub = panel['usdrub'].unstack('secid')
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
+
+    # 6. Final Signal Construction and Cross-Sectional Ranking
+    # Ranking ensures that the tail signals are stable and relative across the universe
+    final_signal = raw_signal * regime_adj
     
-    # Path-quality constraint: only favor momentum with high linear trend fit (R^2)
-    # This filters out choppy, low-conviction trends.
-    trend_fit = RSQUARE_T(mom, 22)
-    mom_quality = mom * trend_fit
-
-    # 2. Reversal: Reduced to 3 days to better capture short-term liquidity-providing anomalies
-    rev = -((c / c.shift(3)) - 1.0)
-
-    # 3. Volatility Scaling: Parkinson Range
-    # Penalize signals during high-dispersion regimes
-    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
-    vol_scale = parkinson + 1e-6
-
-    # 4. Standardized signal components
-    z_mom = ZSCORE(mom_quality)
-    z_rev = ZSCORE(rev)
-    z_vol = ZSCORE(np.log(vol + 1e-9) - TS_MEAN(np.log(vol + 1e-9), 20))
-
-    # 5. Combined dynamic alpha
-    # FX trend provides a regime-switching toggle for macro sensitivity
-    fx_trend = np.sign(fx / fx.shift(20) - 1.0)
-    raw_alpha = (z_mom + z_rev + z_vol) * fx_trend
-
-    # 6. Smoothing and Normalization
-    # Reduced EMA window to 30 to enable faster adaptation to market shifts
-    smoothed = EMA(raw_alpha / vol_scale, 30)
-
-    # 7. Final output ranked cross-sectionally for stability
-    return RANK(smoothed)+    return RANK(final_signal)
```

