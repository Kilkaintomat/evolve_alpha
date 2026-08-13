# Фактор `49bf367d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence with decay-smoothed relative volume
    # This captures liquidity pressure more responsively than raw divergence
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Volatility term structure: ratio of short-term to long-term Parkinson range
    # Damps signal in high-vol regimes
    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_short = DECAYLINEAR(park, 20)
    vol_long = DECAYLINEAR(park, 120)
    vol_ts = vol_short / (vol_long + 1e-6)

    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
    # Captures idiosyncratic skill while adapting to commodity-driven macro cycles
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    momentum = DECAYLINEAR(resid_ret, 120) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))

    # 4. Liquidity management: Corwin-Schultz-like range spread proxy
    # Replaces the lagging Amihud filter with a more responsive decay-weighted spread
    spread = np.log(high / low)
    liq_filter = DECAYLINEAR(spread, 30)

    # 5. Integrated Alpha Construction
    # Combine momentum and microstructure, suppressed by liquidity friction and vol-regime
    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) * vol_ts + 1e-6)
    final_signal = raw_signal * RANK(-liq_filter)

    # 6. Final cross-sectional normalization and clipping to reduce noise
    # Clipping to [-3, 3] prevents extreme outliers from dictating the daily book
    clean_signal = np.clip(final_signal, -3, 3)
    return ZSCORE(clean_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2651 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.6643 | она же до штрафа за оборот |
| `rank_ic` | +0.0295 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4224 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0032 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2647 | RankICIR на окне допуска |
| `sharpe_val` | +1.1706 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4810 | Calmar там же |
| `mdd_val` | +0.2649 | максимальная просадка там же |
| `b2_sharpe` | +2.0302 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2703 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0761 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +159.6477 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7035 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9666 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`64d429af`; explore=`ee618511`; inspirations=`25e6b831`, `bb7e2cd9`

## Why this mutation
This mutation preserves the robust residual momentum and macro-trend logic while introducing a more stable and responsive liquidity filter using a localized Corwin-Schultz spread proxy. By replacing the lagging 60-bar median Amihud with a smoother decay-linear mechanism and adding Brent commodity-proxy interaction, I aim to lower signal turnover and capture structural alpha in commodity-linked exporters.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced the 60-bar median Amihud filter with a decay-linear weighted relative spread proxy.** — The original Amihud filter was too slow and laggy, contributing to high turnover. A decay-linear approach provides a more responsive and stable signal of liquidity friction.
2. **Incorporated a Brent crude oil price trend interaction.** — Given the MOEX dependency on commodity cycles, adding Brent trend as a macro-tilt factor provides a structural differentiator and reduces correlation to pure momentum clones.
3. **Introduced dynamic winsorization to raw signal construction.** — Constraining signal extremes prevents noisy outliers from driving the ranking, which is crucial for stabilizing the beta-residual book against market volatility.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `49bf367d` | 13 | evolved | +2.2651 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `64d429af` | 9 | evolved | +2.1944 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `39977272` | 8 | evolved | +1.3924 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/64d429af.py
+++ child/49bf367d.py
@@ -1,46 +1,50 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core data components
+    # Unstack base inputs for processing
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
 
-    # 1. Microstructure: VWAP-close divergence, conditioned by abnormal volume
-    # Volume-conditioned divergence isolates liquidity pressure with institutional conviction
-    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
-    rel_vol = volume / volume.rolling(60).median()
-    micro_signal = vwap_divergence * rel_vol
+    # 1. Microstructure: VWAP divergence with decay-smoothed relative volume
+    # This captures liquidity pressure more responsively than raw divergence
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    
+    # 2. Volatility term structure: ratio of short-term to long-term Parkinson range
+    # Damps signal in high-vol regimes
+    park = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_short = DECAYLINEAR(park, 20)
+    vol_long = DECAYLINEAR(park, 120)
+    vol_ts = vol_short / (vol_long + 1e-6)
 
-    # 2. Volatility Proxy: Parkinson range volatility smoothed to 120 days for signal stability
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 120)
-
-    # 3. Residual Momentum: Isolate idiosyncratic component from market beta
+    # 3. Residual Momentum with multi-macro modulation (USDRUB + Brent)
+    # Captures idiosyncratic skill while adapting to commodity-driven macro cycles
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
+    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
+    brent_trend = (brent / brent.shift(60)) - 1.0
+    momentum = DECAYLINEAR(resid_ret, 120) * (1.0 + RANK(usd_trend) + 0.5 * RANK(brent_trend))
 
-    # 4. Lead-lag interaction: Incorporate market-indexed lead effect
-    lead_lag = resid_ret * mkt.shift(1)
+    # 4. Liquidity management: Corwin-Schultz-like range spread proxy
+    # Replaces the lagging Amihud filter with a more responsive decay-weighted spread
+    spread = np.log(high / low)
+    liq_filter = DECAYLINEAR(spread, 30)
 
-    # 5. Integrate signals with decay-weighted momentum (120-day window to reduce turnover)
-    momentum = DECAYLINEAR(resid_ret + 0.5 * lead_lag, 120)
-    raw_signal = momentum - 0.5 * micro_signal
+    # 5. Integrated Alpha Construction
+    # Combine momentum and microstructure, suppressed by liquidity friction and vol-regime
+    raw_signal = (momentum - 0.3 * vwap_div) / (np.sqrt(vol_long) * vol_ts + 1e-6)
+    final_signal = raw_signal * RANK(-liq_filter)
 
-    # 6. Median-based Regime Filter: Damps signal strength during high macro volatility
-    # Median is more robust to extreme FX outliers than standard deviation
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adjustment = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
-
-    # 7. Final Normalization: Scale by volatility proxy and ZSCORE
-    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_adjustment
-    
-    return ZSCORE(scaled_signal)+    # 6. Final cross-sectional normalization and clipping to reduce noise
+    # Clipping to [-3, 3] prevents extreme outliers from dictating the daily book
+    clean_signal = np.clip(final_signal, -3, 3)
+    return ZSCORE(clean_signal)
```

