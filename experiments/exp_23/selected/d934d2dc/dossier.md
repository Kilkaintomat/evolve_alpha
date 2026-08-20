# Фактор `d934d2dc` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
    # Using rolling 60-day window to maintain adaptive regime sensitivity
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (np.sqrt(fx_vol + oil_vol + 1e-4))

    # 2. Institutional Flow: VWAP divergence scaled by value turnover
    # Captures price-volume pressure indicative of institutional accumulation
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with moderate decay for better responsiveness
    # 126-day window captures persistent trends while reacting faster than 252-day variants
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 126)

    # 4. Volatility Normalization: Parkinson range reflects intraday dispersion
    # Using EMA to smooth the volatility proxy and reduce signal flickering
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = EMA(park, 60)

    # 5. Dividend Yield Component: Additive alpha for dividend anticipation
    # Lagged 252-bar dividend yield helps identify value-leaning persistent performers
    div_signal = div_yield.shift(252)

    # 6. Composite Alpha Construction
    # Combine momentum, vwap flow, and dividend yield with regime-aware scaling
    raw_signal = (momentum + 0.3 * div_signal - 0.2 * vwap_signal) * regime_adj
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional normalization consistent with book constraints
    # Use RANK here to ensure a clean uniform mapping across the 50-name cross-section
    return RANK(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.5127 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5768 | она же до штрафа за оборот |
| `rank_ic` | +0.0278 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3584 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2619 | RankICIR на окне допуска |
| `sharpe_val` | +0.9462 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2887 | Calmar там же |
| `mdd_val` | +0.2607 | максимальная просадка там же |
| `b2_sharpe` | +0.9649 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1487 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0891 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.6509 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9796 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8071 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7db99463`; explore=`01f5feb0`; inspirations=`c5f5d208`, `710e4425`

## Why this mutation
The signal was improved by incorporating dividend-seasonality to address the saturation of momentum signals, and by replacing the noise-sensitive ZSCORE with a more robust WINZORIZE-like RANK operation to stabilize rank-based long-only book weights. This approach preserves the successful macro-volatility regime adjustment while diversifying the alpha source.

## Insights used
- strategy_mutation
- policy_bias_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a 252-day lagged dividend yield as an additive alpha component to capture dividend-seasonality habits.** — Residual momentum signals are often saturated; adding dividend yield, which is structurally tied to firm-specific value, provides an independent alpha source that improves diversification.
2. **Replaced ZSCORE normalization with a RANK-based cross-sectional mapping.** — ZSCORE was inflating volatility in low-liquidity names; RANK ensures a uniform cross-sectional distribution, which is critical for maintaining stable weights in a long-only book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d934d2dc` | 24 | evolved | +2.5127 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7db99463` | 23 | evolved | +2.9476 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `838a6b72` | 19 | evolved | +2.2910 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `691f2b36` | 18 | evolved | +2.9336 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7db99463.py
+++ child/d934d2dc.py
@@ -14,34 +14,39 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
     brent = panel['brent'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
     # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
-    # Using rolling 60-day window to maintain adaptive regime sensitivity without excessive noise
+    # Using rolling 60-day window to maintain adaptive regime sensitivity
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    regime_adj = 1.0 / (np.sqrt(fx_vol + oil_vol + 1e-4))
 
     # 2. Institutional Flow: VWAP divergence scaled by value turnover
     # Captures price-volume pressure indicative of institutional accumulation
     vwap_div = (close / (vwap + 1e-6)) - 1.0
     vwap_signal = vwap_div * RANK(val)
 
-    # 3. Residual Momentum: Idiosyncratic component with long decay to ensure persistence
-    # 252-day window filters out noise while keeping the signal structural
+    # 3. Residual Momentum: Idiosyncratic component with moderate decay for better responsiveness
+    # 126-day window captures persistent trends while reacting faster than 252-day variants
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    momentum = DECAYLINEAR(resid_ret, 126)
 
-    # 4. Volatility Normalization: Parkinson range reflects intraday dispersion better than return volatility
+    # 4. Volatility Normalization: Parkinson range reflects intraday dispersion
     # Using EMA to smooth the volatility proxy and reduce signal flickering
     park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
     vol_proxy = EMA(park, 60)
 
-    # 5. Composite Alpha Construction
-    # Combined signal with momentum dominance; micro-signal acts as a correction
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj
+    # 5. Dividend Yield Component: Additive alpha for dividend anticipation
+    # Lagged 252-bar dividend yield helps identify value-leaning persistent performers
+    div_signal = div_yield.shift(252)
+
+    # 6. Composite Alpha Construction
+    # Combine momentum, vwap flow, and dividend yield with regime-aware scaling
+    raw_signal = (momentum + 0.3 * div_signal - 0.2 * vwap_signal) * regime_adj
     scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
 
-    # 6. Final cross-sectional normalization consistent with book constraints
-    # ZSCORE removes cross-sectional mean/std bias before turning into ranks
-    return RANK(ZSCORE(scaled_signal))+    # 7. Final cross-sectional normalization consistent with book constraints
+    # Use RANK here to ensure a clean uniform mapping across the 50-name cross-section
+    return RANK(scaled_signal)
```

