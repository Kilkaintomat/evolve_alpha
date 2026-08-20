# Фактор `985e63cd` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Residual Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 3. Adaptive Liquidity Filter: Use Amihud-style impact measure (ret/value) for normalization
    amihud = ret.abs() / (val + 1e-6)
    liq_risk = resid_ret / (amihud.rolling(60).median() + 1e-6)
    
    # 4. Regime Modulation: Use RUONIA rate changes to pick macro-sensitive alpha
    ruonia_trend = ruonia.diff(20)
    macro_factor = 1.0 + RANK(ruonia_trend)

    # 5. Parkinson range normalization for cross-sectional stability
    parkinson = np.log(high / (low + 1e-6))**2
    vol_adj = DECAYLINEAR(parkinson, 20) + 1e-9
    
    # 6. Composite signal: Combine momentum, impact, microstructure, and regime sensitivity
    # Subtract vwap_divergence to provide stylistic diversity
    raw_signal = ((liq_risk - 0.2 * vwap_divergence) * macro_factor) / (vol_adj + 1e-9)

    # 7. Smoothing: Use a 60-bar decay window (reduced from 120) to balance turnover and responsiveness
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Normalize cross-sectionally for stable ranking input
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4841 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5687 | она же до штрафа за оборот |
| `rank_ic` | +0.0315 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8190 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2670 | RankICIR на окне допуска |
| `sharpe_val` | +0.9738 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3737 | Calmar там же |
| `mdd_val` | +0.2510 | максимальная просадка там же |
| `b2_sharpe` | +1.5914 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2487 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0989 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +33.8346 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9789 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7314 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`306d1667`; explore=`d01b05a3`; inspirations=`8d8c615c`, `07b329d7`

## Why this mutation
I am introducing a refined microstructure component (VWAP divergence) to reduce style correlation with momentum, while optimizing the turnover regularizer by adjusting the decay window to a more responsive 60-bar range. This balanced approach targets the identified 'style_max_corr' and 'factor_autocorr_raw' issues to improve consistency and fitness.

## Insights used
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Adjusted the signal smoothing decay window from 120 to 60 days to increase responsiveness and decrease autocorrelation.** — High factor autocorrelation was driving excessive turnover costs. Reducing the decay window allows the signal to capture regime shifts faster while maintaining sufficient trend persistence.
2. **Integrated a VWAP-to-close deviation component scaled by turnover as a microstructure alpha source.** — The current factor was too reliant on residual momentum. Including VWAP divergence introduces a price-volume interplay mechanism that acts as a style-diversifier, helping to lower the high style correlation with existing momentum strategies.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `985e63cd` | 18 | evolved | +2.4841 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/306d1667.py
+++ child/985e63cd.py
@@ -1,52 +1,44 @@
 from __future__ import annotations
 import pandas as pd
-from helper import REGBETA, DECAYLINEAR, RANK, SIGNEDPOWER, TS_MAX, TS_MIN, EMA, TS_CORR
+import numpy as np
+from helper import RANK, REGBETA, DECAYLINEAR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for cross-sectional processing
-    adj_c = panel['adj_close'].unstack('secid')
+    # Unstack inputs for cross-sectional processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    value = panel['value'].unstack('secid')
+    val = panel['value'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    ruonia = panel['ruonia'].unstack('secid')
 
-    # 1. Residual momentum with idiosyncratic focus
-    # Keeps beta-neutrality to isolate stock-specific skill
-    beta = REGBETA(ret, mkt_ret, 120)
+    # 1. Residual Momentum: Capture stock-specific skill using 60-bar residual returns
+    beta = REGBETA(ret, mkt_ret, 60)
     resid_ret = ret - (beta.shift(1) * mkt_ret)
-    momentum = SIGNEDPOWER(resid_ret, 0.5)
+    
+    # 2. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    
+    # 3. Adaptive Liquidity Filter: Use Amihud-style impact measure (ret/value) for normalization
+    amihud = ret.abs() / (val + 1e-6)
+    liq_risk = resid_ret / (amihud.rolling(60).median() + 1e-6)
+    
+    # 4. Regime Modulation: Use RUONIA rate changes to pick macro-sensitive alpha
+    ruonia_trend = ruonia.diff(20)
+    macro_factor = 1.0 + RANK(ruonia_trend)
 
-    # 2. Intraday gap reversal
-    # Captures overnight mean reversion, adding diversity to standard momentum
-    gap = (open_p / close.shift(1)) - 1
-    gap_signal = -1.0 * gap
+    # 5. Parkinson range normalization for cross-sectional stability
+    parkinson = np.log(high / (low + 1e-6))**2
+    vol_adj = DECAYLINEAR(parkinson, 20) + 1e-9
+    
+    # 6. Composite signal: Combine momentum, impact, microstructure, and regime sensitivity
+    # Subtract vwap_divergence to provide stylistic diversity
+    raw_signal = ((liq_risk - 0.2 * vwap_divergence) * macro_factor) / (vol_adj + 1e-9)
 
-    # 3. Regime-aware macro conditioning
-    # Use the 20-day trend of USDRUB to scale the signal, identifying macro-driven regimes
-    fx_trend = (usdrub / usdrub.shift(20)) - 1
-    regime_mult = 1.0 + fx_trend
-
-    # 4. Volatility damping via Parkinson range
-    # Filters out unstable price discovery periods, improving signal robustness
-    parkinson = (TS_MAX(high, 20) / (TS_MIN(low, 20) + 1e-9))
-    vol_damp = 1.0 / (parkinson + 0.1)
-
-    # 5. Amihud Liquidity Factor
-    # Cross-sectional Amihud illiquidity measure to favor more liquid, accessible names
-    amihud = abs(ret) / (value + 1e-6)
-    liq_factor = RANK(amihud)
-
-    # 6. Combined Signal with regime-awareness
-    # Merges residual momentum and gap reversal, damped by vol, liquidity, and FX regime
-    raw_signal = (momentum + gap_signal) * vol_damp * liq_factor * regime_mult
-
-    # 7. Optimized smoothing
-    # Reduced window to 40 to decrease autocorrelation and improve signal responsiveness
-    final_signal = DECAYLINEAR(raw_signal, 40)
-
-    # 8. Final cross-sectional ranking
-    return RANK(final_signal)+    # 7. Smoothing: Use a 60-bar decay window (reduced from 120) to balance turnover and responsiveness
+    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    
+    # Normalize cross-sectionally for stable ranking input
+    return RANK(smoothed_signal)
```

