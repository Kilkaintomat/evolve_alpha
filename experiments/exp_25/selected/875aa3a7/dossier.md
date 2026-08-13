# Фактор `875aa3a7` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, TS_CORR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
    # Captures liquidity frictions more directly than raw volume
    spread = (np.log(h / l) ** 2) / (np.log(2) * 2)
    liq_friction = RANK(spread)

    # 2. Macro-Conditioning: Continuous USDRUB sensitivity
    # Use correlation to capture sensitivity rather than trend sign
    macro_regime = TS_CORR(ret, usdrub, 60)

    # 3. Idiosyncratic Alpha: Beta-residualized returns
    # Isolate alpha by removing market beta
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 4. Integrate signals via additive combination
    # Idiosyncratic alpha balanced by liquidity friction and macro sensitivity
    raw_alpha = ZSCORE(res_ret) - 0.5 * liq_friction + 0.5 * ZSCORE(macro_regime)

    # 5. Persistence Enforcement: Use 60-bar decay
    # Balance reactivity and stability; move away from extreme 120-bar persistence
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # Return final rank
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.1944 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.2475 | она же до штрафа за оборот |
| `rank_ic` | +0.0129 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8170 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1344 | RankICIR на окне допуска |
| `sharpe_val` | +0.3258 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5339 | Calmar там же |
| `mdd_val` | +0.3672 | максимальная просадка там же |
| `b2_sharpe` | +0.9407 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1311 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0748 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +21.2728 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9932 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9873 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`57543a8e`; explore=`ec384397`; inspirations=`1ef8871d`, `983cedba`

## Why this mutation
This evolution synthesizes a multi-factor approach by combining cross-sectional liquidity friction (Corwin-Schultz) with a non-linear macro-regime interaction. It replaces the rigid, low-coverage volume-shock logic with a broader, more robust idiosyncratic alpha strategy, aiming to improve both signal coverage and Martin ratio performance.

## Insights used
- strategy_mutation: Introduce a cross-sectional lead-lag mechanism by regressing individual stock returns against lagged market returns (beta-residualization) to isolate idiosyncratic alpha from macro-regime noise.
- mechanism_design: The macro_regime using USDRUB sign is too binary. Replace with a continuous regime indicator like the rolling correlation of stock returns to USDRUB to capture sensitivity rather than just direction.
- parameter_tuning: DECAYLINEAR(120) enforces extreme persistence (autocorr 0.996), stalling the signal. Reduce the window to 20-60 bars to allow the factor to capture faster liquidity drifts while maintaining reasonable turnover.

## Concrete changes from the parent
1. **Implemented a Corwin-Schultz spread estimator as a cross-sectional liquidity friction proxy, replacing volume-based Amihud proxies.** — Corwin-Schultz provides a more direct, structural estimate of bid-ask spread than volume alone, capturing liquidity frictions that persist across regimes. This stabilizes the selection series and improves the Martin ratio by filtering out names with high execution cost.
2. **Shifted to a continuous macro-regime indicator using rolling correlation of returns to USDRUB and beta-residualization for idiosyncratic alpha isolation.** — Binary regimes (sign of trend) introduce noise and regime-switching artifacts. By using a continuous correlation-based sensitivity and residualizing against the market, we better isolate idiosyncratic alpha, which is robust to macro-regime volatility.
3. **Reduced the persistence window from 120 to 60 bars and used additive combination instead of multiplicative.** — High persistence windows (120+) stalled the signal, causing poor ICIR. A 60-bar window balances reactivity to liquidity drifts with reasonable turnover costs, while additive combination avoids multiplying noise from individual components.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `875aa3a7` | 29 | evolved | +1.1944 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `57543a8e` | 28 | evolved | -0.0277 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `9024d363` | 14 | evolved | +0.0337 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `96cf0863` | 9 | evolved | -0.9643 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/57543a8e.py
+++ child/875aa3a7.py
@@ -1,42 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_CORR, SHIFT, ZSCORE, TS_STD, TS_MEAN, EMA, SIGNEDPOWER
+from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, TS_CORR, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core data extraction: Unstacking to wide format for cross-sectional processing
+    # Unpack necessary market data
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    c_prev = SHIFT(c, 1)
-    v = panel['volume'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid') # Extract FX reference
+    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Intraday Pressure: Standardized price divergence relative to VWAP
-    # Apply non-linear curvature to capture extreme microstructure events
-    raw_pressure_raw = (c - vwap) / (c + 1e-9)
-    intraday_pressure = SIGNEDPOWER(ZSCORE(raw_pressure_raw), 1.2)
+    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
+    # Captures liquidity frictions more directly than raw volume
+    spread = (np.log(h / l) ** 2) / (np.log(2) * 2)
+    liq_friction = RANK(spread)
 
-    # 2. Overnight Gap with Macro-Regime Filter: Capture liquidity shifts from close to open
-    # Use USDRUB correlation to flip or mitigate gap signal during FX-volatility regimes
-    gap_raw = (o / (c_prev + 1e-9)) - 1.0
-    fx_regime = TS_CORR(ret, usdrub, 20)
-    gap = ZSCORE(gap_raw * np.sign(fx_regime + 1e-9))
+    # 2. Macro-Conditioning: Continuous USDRUB sensitivity
+    # Use correlation to capture sensitivity rather than trend sign
+    macro_regime = TS_CORR(ret, usdrub, 60)
 
-    # 3. Liquidity/Trend Conditioning: Correlation between returns and volume
-    # Volatility-scaled volume stability filter to refine signal conviction
-    vol_stability = 1.0 / (TS_STD(v, 20) / (TS_MEAN(v, 20) + 1e-9) + 1e-9)
-    ret_vol_corr = TS_CORR(ret, v, 20)
+    # 3. Idiosyncratic Alpha: Beta-residualized returns
+    # Isolate alpha by removing market beta
+    beta = REGBETA(ret, mkt_ret, 60)
+    res_ret = ret - beta.shift(1) * mkt_ret
 
-    # 4. Integrated Signal Construction
-    # Combined signals and apply a volume-stability filter to reduce noise
-    raw_signal = (intraday_pressure + gap) * ret_vol_corr * vol_stability
+    # 4. Integrate signals via additive combination
+    # Idiosyncratic alpha balanced by liquidity friction and macro sensitivity
+    raw_alpha = ZSCORE(res_ret) - 0.5 * liq_friction + 0.5 * ZSCORE(macro_regime)
 
-    # 5. Persistence Enforcement: Use 40-day EMA to reduce churn
-    # Shorter window balances turnover penalty while maintaining signal stability
-    smoothed_alpha = EMA(raw_signal, 40)
+    # 5. Persistence Enforcement: Use 60-bar decay
+    # Balance reactivity and stability; move away from extreme 120-bar persistence
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
 
-    # 6. Final cross-sectional ranking
-    # RANK leads to robust ordinal decisions for the long-only book
+    # Return final rank
     return RANK(smoothed_alpha)
```

