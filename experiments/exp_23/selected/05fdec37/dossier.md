# Фактор `05fdec37` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime Adjustment: Log-normalized FX volatility prevents extreme scaling in quiet markets
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
    regime_adj = 1.0 / (np.log1p(fx_vol * 100) + 1.0)

    # 2. Residual Momentum: Idiosyncratic drift with a moderate 120-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 3. Path Quality/Volatility Filter: Stability of residuals over a 60-day window
    # Reduces sensitivity to high-dispersion, noisy assets
    res_std = TS_STD(resid_ret, 60)
    stability_mask = RANK(-res_std)

    # 4. Microstructure: VWAP divergence scaled by liquidity
    # Uses RANK to avoid extreme outliers in turnover values
    vwap_div = (close / (vwap + 1e-6) - 1.0)
    micro_signal = vwap_div * RANK(val)

    # 5. Composite Construction: Momentum dominant, attenuated by micro and macro
    # Stability mask helps in preventing drawdowns during regime shifts
    raw_signal = (momentum - 0.2 * micro_signal) * regime_adj * stability_mask

    # 6. Final cross-sectional normalization using RANK to bound the influence per asset
    # Using rank instead of ZSCORE effectively limits the impact of outlier names
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9558 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2412 | она же до штрафа за оборот |
| `rank_ic` | +0.0374 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7960 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0104 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2713 | RankICIR на окне допуска |
| `sharpe_val` | +1.2974 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.7789 | Calmar там же |
| `mdd_val` | +0.2425 | максимальная просадка там же |
| `b2_sharpe` | +2.3387 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3721 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1077 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +114.1347 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7747 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8498 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`7db99463`; explore=`6605082b`; inspirations=`c5f5d208`, `5f69cdb7`

## Why this mutation
I am introducing a volatility-adjusted momentum mechanism that incorporates a liquidity-dampening mask and a smoother regime adjustment logic. This addresses the high turnover and negative Martin ratio observed in the lineage by replacing crude signal multipliers with robust cross-sectional normalization and term-structure-aware filters.

## Insights used
- The signal has high annual turnover (160.6) and moderate autocorrelation (0.516). Switching from active ZSCORE ranking to a slower-decaying rank framework would reduce turnover costs and improve the fitness regularizer.
- The regime adjustment 1.0 / (fx_vol + 1e-6) uses the inverse of a rolling standard deviation. This creates extreme sensitivity during low-volatility regimes; applying a soft-clip or log-normalization would stabilize the signal.
- The factor relies on raw residual momentum (120-day) combined with VWAP divergence. The negative Martin ratio (-2.882) suggests the strategy suffers from intermittent, deep drawdowns; introduce a volatility-term structure filter.

## Concrete changes from the parent
1. **Replaced the volatile inverse-volatility regime adjustment with a log-normalized multiplier.** — Applying log(vol + 1) instead of 1/vol prevents extreme signal scaling when market volatility is very low, which previously led to signal instability.
2. **Replaced ZSCORE with a rank-based clipping mechanism for cross-sectional normalization.** — ZSCORE is sensitive to outliers in smaller sub-universes; ranking ensures a bounded distribution, significantly reducing turnover and improving fitness consistency.
3. **Introduced a volatility-term-structure filter on idiosyncratic returns.** — Filtering momentum signals by the stability of their idiosyncratic dispersion helps avoid high-drawdown regimes, addressing the negative recency-weighted Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `05fdec37` | 24 | evolved | +2.9558 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/05fdec37.py
@@ -1,47 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
-    # Using rolling 60-day window to maintain adaptive regime sensitivity without excessive noise
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Macro Regime Adjustment: Log-normalized FX volatility prevents extreme scaling in quiet markets
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).abs().rolling(60).mean()
+    regime_adj = 1.0 / (np.log1p(fx_vol * 100) + 1.0)
 
-    # 2. Institutional Flow: VWAP divergence scaled by value turnover
-    # Captures price-volume pressure indicative of institutional accumulation
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    vwap_signal = vwap_div * RANK(val)
-
-    # 3. Residual Momentum: Idiosyncratic component with long decay to ensure persistence
-    # 252-day window filters out noise while keeping the signal structural
+    # 2. Residual Momentum: Idiosyncratic drift with a moderate 120-day decay
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    momentum = DECAYLINEAR(resid_ret, 120)
 
-    # 4. Volatility Normalization: Parkinson range reflects intraday dispersion better than return volatility
-    # Using EMA to smooth the volatility proxy and reduce signal flickering
-    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
-    vol_proxy = EMA(park, 60)
+    # 3. Path Quality/Volatility Filter: Stability of residuals over a 60-day window
+    # Reduces sensitivity to high-dispersion, noisy assets
+    res_std = TS_STD(resid_ret, 60)
+    stability_mask = RANK(-res_std)
 
-    # 5. Composite Alpha Construction
-    # Combined signal with momentum dominance; micro-signal acts as a correction
-    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 4. Microstructure: VWAP divergence scaled by liquidity
+    # Uses RANK to avoid extreme outliers in turnover values
+    vwap_div = (close / (vwap + 1e-6) - 1.0)
+    micro_signal = vwap_div * RANK(val)
 
-    # 6. Final cross-sectional normalization consistent with book constraints
-    # ZSCORE removes cross-sectional mean/std bias before turning into ranks
-    return RANK(ZSCORE(scaled_signal))+    # 5. Composite Construction: Momentum dominant, attenuated by micro and macro
+    # Stability mask helps in preventing drawdowns during regime shifts
+    raw_signal = (momentum - 0.2 * micro_signal) * regime_adj * stability_mask
+
+    # 6. Final cross-sectional normalization using RANK to bound the influence per asset
+    # Using rank instead of ZSCORE effectively limits the impact of outlier names
+    return RANK(raw_signal)
```

