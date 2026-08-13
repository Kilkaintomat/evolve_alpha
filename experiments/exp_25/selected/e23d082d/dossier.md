# Фактор `e23d082d` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 24
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction for price, volume, and intraday range
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Parkinson Range Volatility: Captures intraday risk-premia diffusion
    # Used as a proxy for volatility regime to scale the signal dynamically
    parkinson_vol = (np.log(h / (l + 1e-9)))**2 / (4 * np.log(2))
    vol_regime = EMA(parkinson_vol, 60)
    
    # 2. Liquidity-adjusted Reversal: Residualized by trailing abnormal volume
    # Abnormal volume filters out noise and identifies high-liquidity impact events
    avg_vol = EMA(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    rev_signal = -1.0 * (ret - TS_MEAN(ret, 20)) / (abnormal_vol + 1e-9)

    # 3. Volatility-conditioned Alpha construction
    # Scale alpha by inverse volatility-regime to prioritize low-volatility/stable regimes
    # Higher parkinson vol indicates high uncertainty, dampening the signal
    raw_alpha = ZSCORE(rev_signal) * (1.0 / (vol_regime + 1e-9))

    # 4. Smoothing: EMA-90 to ensure signal persistence beyond execution decay horizon
    # Reduced turnover by balancing reactivity with longer lookback periods
    smoothed_alpha = EMA(raw_alpha, 90)

    # 5. Final RANK cross-sectional output
    # Ensures robustness to volatility outliers and regime shifts
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.1426 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.0334 | она же до штрафа за оборот |
| `rank_ic` | +0.0004 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -4.8315 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2287 | RankICIR на окне допуска |
| `sharpe_val` | -0.0911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1761 | Calmar там же |
| `mdd_val` | +0.4569 | максимальная просадка там же |
| `b2_sharpe` | -1.0220 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1524 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0209 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.6843 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9799 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`559c4d6e`; explore=`62ab01e9`; inspirations=`72be62d8`, `4a4408bd`

## Why this mutation
I am introducing a volatility-regime toggle using Parkinson Range to better capture market uncertainty, combined with a liquidity-adjusted reversal signal to address the low RankIC issues noted in the lineage. By refining the signal with a non-linear interaction and adjusting the smoothing window, I aim to balance persistence with responsiveness to survive execution costs.

## Insights used
- [turnover_optimization]
- [mechanism_diversification]
- [logic_mutation]

## Concrete changes from the parent
1. **Replaced simple return-mean-reversion with a Parkinson-Range-scaled liquidity-adjusted reversal.** — Parkinson Range (high/low) better captures intraday volatility and risk premia than simple returns, increasing the robustness of the signal against regime shifts. This helps differentiate the factor from simple momentum-based clones.
2. **Added a volatility-regime toggle to scale the factor components dynamically.** — Scaling by rolling market volatility allows the factor to dampen its signal during high-volatility, low-information regimes, preventing the signal from churning needlessly during market-wide stress.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e23d082d` | 24 | evolved | -4.1426 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `559c4d6e` | 19 | evolved | +0.5100 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1d7473c6` | 18 | evolved | -0.0976 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c378ab0c` | 6 | evolved | -0.4033 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `2f52a0ce` | 5 | evolved | +2.8480 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1d5052f5` | 4 | evolved | -1.9738 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/559c4d6e.py
+++ child/e23d082d.py
@@ -1,44 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, TS_MEAN, EMA, TS_CORR, TS_STD
+from helper import ZSCORE, RANK, EMA, TS_STD, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Core price and context data extraction
+    # Core data extraction for price, volume, and intraday range
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
     v = panel['turnover'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    cp = c.shift(1)
 
-    # 1. Volatility-weighted overnight gap to measure diffusion
-    # Scaling by TS_STD incorporates market uncertainty
-    vol_scale = TS_STD(ret, 20)
-    gap = (o / (cp + 1e-9) - 1.0) * vol_scale
-    norm_gap = ZSCORE(gap)
+    # 1. Parkinson Range Volatility: Captures intraday risk-premia diffusion
+    # Used as a proxy for volatility regime to scale the signal dynamically
+    parkinson_vol = (np.log(h / (l + 1e-9)))**2 / (4 * np.log(2))
+    vol_regime = EMA(parkinson_vol, 60)
+    
+    # 2. Liquidity-adjusted Reversal: Residualized by trailing abnormal volume
+    # Abnormal volume filters out noise and identifies high-liquidity impact events
+    avg_vol = EMA(v, 60)
+    abnormal_vol = v / (avg_vol + 1e-9)
+    rev_signal = -1.0 * (ret - TS_MEAN(ret, 20)) / (abnormal_vol + 1e-9)
 
-    # 2. Amihud-inspired price-VWAP liquidity pressure
-    # Captures institutional footprint left after liquidity depletion
-    price_pressure = (c / (vwap + 1e-9)) - 1.0
-    
-    # 3. Macro-Conditioned Tilt
-    # Adding correlation to USDRUB to diversify away from pure microstructure
-    macro_tilt = TS_CORR(ret, usdrub, 60)
+    # 3. Volatility-conditioned Alpha construction
+    # Scale alpha by inverse volatility-regime to prioritize low-volatility/stable regimes
+    # Higher parkinson vol indicates high uncertainty, dampening the signal
+    raw_alpha = ZSCORE(rev_signal) * (1.0 / (vol_regime + 1e-9))
 
-    # 4. Fusion of alpha sources
-    # Using ZSCORE for each component maintains structural orthogonality
-    # Clipping abnormal volume prevents outliers from dominating the rank
-    avg_vol = TS_MEAN(v, 60)
-    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
-    
-    alpha_raw = norm_gap + 0.8 * ZSCORE(price_pressure) + 0.3 * ZSCORE(macro_tilt) + 0.4 * ZSCORE(abnormal_vol)
+    # 4. Smoothing: EMA-90 to ensure signal persistence beyond execution decay horizon
+    # Reduced turnover by balancing reactivity with longer lookback periods
+    smoothed_alpha = EMA(raw_alpha, 90)
 
-    # 5. Smoothing with 60-bar EMA to optimize turnover
-    # Increased window reduces signal churn and turnover-related penalty (0.160 -> lower)
-    smoothed_alpha = EMA(alpha_raw, 60)
-
-    # 6. Final cross-sectional ranking
-    # RANK ensures robustness against extreme volatility regime shifts
+    # 5. Final RANK cross-sectional output
+    # Ensures robustness to volatility outliers and regime shifts
     return RANK(smoothed_alpha)
```

