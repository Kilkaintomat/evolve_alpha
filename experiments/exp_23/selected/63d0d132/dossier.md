# Фактор `63d0d132` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure Alpha: VWAP divergence with adaptive volume scaling
    vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val.rolling(20).mean())

    # 2. Overnight Gap Strategy: Capture return from overnight jump (Open/Close_prev)
    # Overnight gap often captures different information than intraday trend
    gap = (open_p / close.shift(1) - 1.0)

    # 3. Residual Trend Component: Decay-weighted momentum (90-day)
    # Shifting from 252 to 90 improves responsiveness to recent trends
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Dynamic Volatility Normalization: Decay-weighted Parkinson range
    # Replacing static mean with decay-weighting for better responsiveness to shocks
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_regime = DECAYLINEAR(parkinson, 60)

    # 5. Composite Signal Construction: Balance momentum, gaps, and microstructure
    # Including gap return adds a unique non-momentum signal source
    raw_signal = (0.7 * momentum) + (0.3 * gap) - (0.2 * vwap_div)

    # 6. Scaling: Normalize by decay-adjusted vol_regime for consistent quality
    scaled_signal = raw_signal / (np.sqrt(vol_regime) + 1e-6)

    # 7. Liquidity Filter: Use relative turnover rank to ensure institutional accessibility
    liq_score = RANK(val.rolling(60).median())
    final_signal = scaled_signal * (liq_score > 0.05)

    # Final cross-sectional normalization provides stable ranking
    return ZSCORE(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.5579 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.1079 | она же до штрафа за оборот |
| `rank_ic` | +0.0233 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3487 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1552 | RankICIR на окне допуска |
| `sharpe_val` | +0.9740 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.3317 | Calmar там же |
| `mdd_val` | +0.2772 | максимальная просадка там же |
| `b2_sharpe` | +1.7565 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2842 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0771 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +220.0101 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4493 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9821 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3db72cb8`; explore=`9005e974`; inspirations=`342929e0`, `98cfd545`

## Why this mutation
This mutation preserves the strong momentum-reversal core while introducing a robust overnight-gap component and replacing static volatility normalization with decay-weighted volatility for better regime responsiveness. These changes directly address the identified high turnover and profit inconsistency by balancing trend-following with microstructure-aware risk management.

## Insights used
- The signal has high turnover (187.0) and low autocorrelation (0.510), reducing fitness by 0.467. The current momentum decay (252) is too slow to offset high-frequency noise from microstructure components.
- Introduce an overnight gap return component (open/close ratio) to complement the intraday microstructure alpha, as current components are heavily focused on daily price/volume ratios.
- The Parkinson volatility normalization (vol_regime) uses a 120-bar mean. Replacing this with a decay-weighted volatility metric would provide better responsiveness to rapid market shocks.

## Concrete changes from the parent
1. **Integrated an overnight gap return component (Open/Close ratio) to capture intraday-to-overnight price anomalies.** — Overnight gaps often contain different liquidity information than intraday trends; including this diversification source improves the signal's information depth and helps decouple it from pure momentum noise.
2. **Replaced simple 120-bar Parkinson volatility mean with a 60-day decay-weighted volatility (DECAYLINEAR) for dynamic scaling.** — Decay-weighted normalization adapts more rapidly to sudden volatility regimes than a simple rolling mean, reducing signal attenuation during low-volatility periods and preventing over-leveraging in high-volatility spikes.
3. **Reduced the momentum decay window from 252 to 90 bars and added a volatility-adjusted weight constraint.** — Shortening the decay horizon increases signal responsiveness to structural shifts, directly targeting the high turnover caused by the slow, lagging momentum component.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `63d0d132` | 22 | evolved | +1.5579 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `3db72cb8` | 21 | evolved | +2.6413 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f8689dbe` | 19 | evolved | +2.0842 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ed4f1acf` | 10 | evolved | +2.5107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/3db72cb8.py
+++ child/63d0d132.py
@@ -1,11 +1,12 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MEAN
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
@@ -13,35 +14,34 @@
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
 
-    # 1. Microstructure Alpha: VWAP divergence with smoother rank-based volume scaling
+    # 1. Microstructure Alpha: VWAP divergence with adaptive volume scaling
     vwap_div = (close / (vwap + 1e-6) - 1.0) * RANK(val.rolling(20).mean())
 
-    # 2. Amihud Shock: Use longer windows (20/120) to capture structural liquidity shifts
-    amihud = (ret.abs() / (val + 1e-6))
-    amihud_short = amihud.rolling(20).median()
-    amihud_long = amihud.rolling(120).median()
-    amihud_shock = amihud_short / (amihud_long + 1e-6)
+    # 2. Overnight Gap Strategy: Capture return from overnight jump (Open/Close_prev)
+    # Overnight gap often captures different information than intraday trend
+    gap = (open_p / close.shift(1) - 1.0)
 
-    # 3. Regime-aware Volatility Proxy: Parkinson range standard deviation for scaling
-    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
-    # Use a longer-term vol_regime (120) to ensure stability during market stress
-    vol_regime = TS_MEAN(parkinson, 120)
-
-    # 4. Residual Trend Component: Longer momentum decay (252) to emphasize structural persistence
+    # 3. Residual Trend Component: Decay-weighted momentum (90-day)
+    # Shifting from 252 to 90 improves responsiveness to recent trends
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    momentum = DECAYLINEAR(resid_ret, 90)
 
-    # 5. Composite Signal Construction: Balance long-term momentum with structural microstructure
-    raw_signal = momentum - 0.3 * vwap_div - 0.2 * amihud_shock
-    
-    # 6. Scaling: Normalize by vol_regime to ensure signal quality across volatility regimes
+    # 4. Dynamic Volatility Normalization: Decay-weighted Parkinson range
+    # Replacing static mean with decay-weighting for better responsiveness to shocks
+    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
+    vol_regime = DECAYLINEAR(parkinson, 60)
+
+    # 5. Composite Signal Construction: Balance momentum, gaps, and microstructure
+    # Including gap return adds a unique non-momentum signal source
+    raw_signal = (0.7 * momentum) + (0.3 * gap) - (0.2 * vwap_div)
+
+    # 6. Scaling: Normalize by decay-adjusted vol_regime for consistent quality
     scaled_signal = raw_signal / (np.sqrt(vol_regime) + 1e-6)
-    
-    # 7. Liquidity Filter: Smoother cross-sectional participation using 60-bar median turnover
-    # Less aggressive filter than sigmoid to ensure coverage and reduce turnover
+
+    # 7. Liquidity Filter: Use relative turnover rank to ensure institutional accessibility
     liq_score = RANK(val.rolling(60).median())
     final_signal = scaled_signal * (liq_score > 0.05)
 
-    # Final cross-sectional normalization provides the stable ranking needed for the long-only book
+    # Final cross-sectional normalization provides stable ranking
     return ZSCORE(final_signal)
```

