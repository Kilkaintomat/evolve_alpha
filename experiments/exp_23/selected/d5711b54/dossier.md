# Фактор `d5711b54` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Microstructure: VWAP divergence to capture institutional price pressure
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Overnight Gap: Capture overnight sentiment distinct from intraday momentum
    gap = (open_p / close.shift(1)) - 1.0
    
    # 3. Path-Quality: Residual Parkinson vol to isolate idiosyncratic noise
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = EMA(parkinson, 120)
    
    # 4. Momentum: Residual component with 250-bar decay for structural persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 5. Macro-tilt: Combine USDRUB and BRENT momentum for regime modulation
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    brent_mom = (brent / brent.shift(20) - 1.0)
    regime_adj = (1.0 / (fx_vol + 1e-6)) * (1.0 + brent_mom)

    # 6. Integrate signals: momentum, gap risk, and microstructure
    # Combine components with non-linear weighting to reduce turnover
    raw_signal = (momentum - 0.1 * vwap_divergence + 0.5 * gap) * regime_adj
    
    # 7. Quality Filter: AMI-HUD based liquidity filter
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
    liq_filter = 1.0 - RANK(amihud)
    
    # 8. Scale and Transform: Use signed power to dampen outliers and normalize
    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
    transformed_signal = SIGNEDPOWER(scaled_signal, 0.5)
    
    return ZSCORE(transformed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.0645 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5830 | она же до штрафа за оборот |
| `rank_ic` | +0.0170 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9540 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1621 | RankICIR на окне допуска |
| `sharpe_val` | +0.4061 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5875 | Calmar там же |
| `mdd_val` | +0.3603 | максимальная просадка там же |
| `b2_sharpe` | +1.0920 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1456 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1034 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +207.3849 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2744 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8172 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`691f2b36`; explore=`e1fdc0ed`; inspirations=`06c098c4`, `19f9d0d6`

## Why this mutation
The prior signal suffered from high turnover and style crowding. This mutation introduces a non-linear liquidity-momentum interaction and an overnight gap component to diversify the alpha source and improve signal persistence.

## Insights used
- [turnover_reduction][harmful][high]
- [mechanism_expansion][beneficial][high]
- [cross_sectional_logic][beneficial][medium]

## Concrete changes from the parent
1. **Integrated an overnight gap component (Open/Close vs Close_prev/Close) to decompose intraday from overnight sentiment.** — Overnight information diffusion differs from intraday price pressure; adding this source diversifies the alpha signal and reduces dependence on pure momentum.
2. **Applied SIGNEDPOWER(x, 0.5) to the final signal before ZSCORE normalization.** — This non-linear transformation dampens the impact of extreme outliers and improves the Martin ratio by creating a more robust rank response.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `d5711b54` | 19 | evolved | +1.0645 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `691f2b36` | 18 | evolved | +2.9336 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/691f2b36.py
+++ child/d5711b54.py
@@ -1,49 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract data components
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
+    # 1. Microstructure: VWAP divergence to capture institutional price pressure
+    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
     
-    # 2. Path-Quality: Parkinson range volatility log-squared range
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    # Add a short-term vol-of-vol component: rolling std of Parkinson range (10 bars) to capture regime switches
-    vol_shock = parkinson.rolling(10).std()
-    vol_proxy = DECAYLINEAR(parkinson, 120) + 0.5 * vol_shock
+    # 2. Overnight Gap: Capture overnight sentiment distinct from intraday momentum
+    gap = (open_p / close.shift(1)) - 1.0
     
-    # 3. Residual Momentum: Use longer 360-day decay to drive persistent momentum
+    # 3. Path-Quality: Residual Parkinson vol to isolate idiosyncratic noise
+    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
+    vol_proxy = EMA(parkinson, 120)
+    
+    # 4. Momentum: Residual component with 250-bar decay for structural persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    momentum = DECAYLINEAR(resid_ret, 250)
 
-    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
+    # 5. Macro-tilt: Combine USDRUB and BRENT momentum for regime modulation
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+    brent_mom = (brent / brent.shift(20) - 1.0)
+    regime_adj = (1.0 / (fx_vol + 1e-6)) * (1.0 + brent_mom)
 
-    # 5. Integrate signal components
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    # 6. Integrate signals: momentum, gap risk, and microstructure
+    # Combine components with non-linear weighting to reduce turnover
+    raw_signal = (momentum - 0.1 * vwap_divergence + 0.5 * gap) * regime_adj
     
-    # 6. Normalize by volatility proxy
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+    # 7. Quality Filter: AMI-HUD based liquidity filter
+    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
+    liq_filter = 1.0 - RANK(amihud)
     
-    # 7. Smooth Liquidity Filter: Use sigmoid on Amihud to avoid binary thresholding
-    amihud = (ret.abs() / (val + 1e-6)).rolling(20).median()
-    # Sigmoid function maps liquidity to (0, 1) range to smoothly transition weight
-    liq_filter = 1.0 / (1.0 + np.exp(10 * (amihud - amihud.rolling(60).median())))
+    # 8. Scale and Transform: Use signed power to dampen outliers and normalize
+    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
+    transformed_signal = SIGNEDPOWER(scaled_signal, 0.5)
     
-    final_signal = scaled_signal * liq_filter
-
-    # 8. Final cross-sectional normalization for a stable ranking
-    return ZSCORE(final_signal)+    return ZSCORE(transformed_signal)
```

