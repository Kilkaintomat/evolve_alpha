# Фактор `0187c9dd` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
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
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Liquidity Divergence: Identifying price impact anomalies smoothed for stability
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    liq_div = RANK(EMA(amihud - TS_MEAN(amihud, 60), 20))

    # 5. Overnight component: Gap signal with soft-capped volume filter to avoid spikes
    gap = (o / c.shift(1)) - 1.0
    vol_ratio_capped = np.tanh(vol / TS_MEAN(vol, 60))
    gap_signal = RANK(EMA(gap, 60)) * RANK(vol_ratio_capped)

    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
    usd_trend = RANK((usdrub / usdrub.shift(60)) - 1.0)

    # 7. Style Diversification: Incorporate dividend yield to reduce momentum crowding
    yield_signal = RANK(div_yield)

    # 8. Composite construction: Weighted ensemble with macro-interaction
    # Weights adjusted to favor more stable liquidity and macro components over crowded momentum
    raw_signal = (0.25 * trend_signal + 0.2 * gap_signal - 0.15 * cs_spread - 0.15 * liq_div + 0.1 * yield_signal + 0.15 * usd_trend) * vol_dampener

    # Final cross-sectional ranking
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4660 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6449 | она же до штрафа за оборот |
| `rank_ic` | +0.0364 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.8763 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2988 | RankICIR на окне допуска |
| `sharpe_val` | +1.2385 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6618 | Calmar там же |
| `mdd_val` | +0.2529 | максимальная просадка там же |
| `b2_sharpe` | +2.4496 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4718 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1304 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +71.5683 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9492 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9938 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`95876600`; explore=`ddc33197`; inspirations=`aa7e29a9`, `4c274e5f`

## Why this mutation
I am shifting the signal ensemble to reduce dependency on residual momentum by strengthening microstructure and macro-conditioning components. This addresses the high style correlation and signal turnover by replacing the volatile dist_to_high measure with a more robust liquidity-divergence metric and smoothing the volume-gap response.

## Insights used
- The factor has high annual turnover (74.6) despite high autocorr (0.915). This suggests component noise is causing excessive churn. Reduce turnover by increasing the EMA window for the gap_signal component.
- The gap component uses vol / TS_MEAN(vol, 60), which leads to extreme spikes. Apply a soft-sign or tanh transformation to the volume ratio to dampen influence of volume anomalies in the turnover.
- Introduce a macro-conditioned component using USDRUB changes. Current performance is heavily equity-internal. Correlating the factor with lagged USDRUB returns could add unique macro-alpha.

## Concrete changes from the parent
1. **Replaced the 'dist_to_high' rank with a 'liquidity_divergence' measure and smoothed the gap component.** — Liquidity divergence captures price impact per unit volume, which is a structural microstructure anomaly that provides better diversification than simple price distance. Smoothing the volume component prevents spikes in the gap signal, reducing yearly turnover and lowering the turnover regularizer penalty.
2. **Integrated an USDRUB-trend macro factor and applied tanh-based volume ratio capping.** — Macro-conditioning with USDRUB captures regime-dependent alpha, helping to reduce the overall style correlation (style_max_corr) by providing an orthogonal source of returns. Tanh squashing on volume ratios prevents outliers from dominating the cross-sectional rank, leading to more stable factor behavior.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0187c9dd` | 23 | evolved | +3.4660 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `95876600` | 20 | evolved | +2.4716 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `afd52c02` | 19 | evolved | +3.3386 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b97ea609` | 18 | evolved | +3.5866 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/95876600.py
+++ child/0187c9dd.py
@@ -1,39 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN
+from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking core data for cross-sectional operations; using adjusted prices for consistency
+    # Unstack data for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
     vol = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    c_prev = c.shift(1)
+    usdrub = panel['usdrub'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Beta-neutralized trend component with extended window (120) to increase signal persistence
+    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
+    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    cs_spread = RANK(EMA(hl_ratio, 20))
+
+    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
+    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
+    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
+    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)
+
+    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
     beta = REGBETA(ret, mkt_ret, 60).shift(1)
     res_ret = ret - beta * mkt_ret
-    # Using EMA(120) to capture longer-term drift; reducing turnover vs short-term EMA
     trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))
 
-    # 2. VWAP pressure: Captures intraday mean-reversion exhaustion
-    # Measures the deviation of close from volume-weighted average price
-    vwap_pressure = RANK(c / vwap.replace(0, 1e-9) - 1.0)
+    # 4. Liquidity Divergence: Identifying price impact anomalies smoothed for stability
+    amihud = (ret.abs() / vol.replace(0, 1e-9))
+    liq_div = RANK(EMA(amihud - TS_MEAN(amihud, 60), 20))
 
-    # 3. Liquidity-weighted overnight gap with 60-day smoothing to avoid fast-response noise
-    gap = (o / c_prev) - 1.0
-    gap_signal = RANK(EMA(gap, 60)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))
+    # 5. Overnight component: Gap signal with soft-capped volume filter to avoid spikes
+    gap = (o / c.shift(1)) - 1.0
+    vol_ratio_capped = np.tanh(vol / TS_MEAN(vol, 60))
+    gap_signal = RANK(EMA(gap, 60)) * RANK(vol_ratio_capped)
 
-    # 4. Composite signal construction
-    # Combining trend, gap, and microstructure signals
-    # Added path-quality filtering by dampening signals with high cross-sectional std of recent history
-    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.3 * vwap_pressure)
-    
-    # Final ranking with stability-focused decay
-    # Lower turnover achieved by using longer EMA windows, improving the RankICIR
+    # 6. Macro-Conditioning: USDRUB trend to provide orthogonal style exposure
+    usd_trend = RANK((usdrub / usdrub.shift(60)) - 1.0)
+
+    # 7. Style Diversification: Incorporate dividend yield to reduce momentum crowding
+    yield_signal = RANK(div_yield)
+
+    # 8. Composite construction: Weighted ensemble with macro-interaction
+    # Weights adjusted to favor more stable liquidity and macro components over crowded momentum
+    raw_signal = (0.25 * trend_signal + 0.2 * gap_signal - 0.15 * cs_spread - 0.15 * liq_div + 0.1 * yield_signal + 0.15 * usd_trend) * vol_dampener
+
+    # Final cross-sectional ranking
     return RANK(raw_signal)
```

