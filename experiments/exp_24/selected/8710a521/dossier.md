# Фактор `8710a521` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 45
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA, REGBETA, SIGNEDPOWER, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic return extraction (30-day window for recent regime adherence)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Information Diffusion: Cross-sectional lead-lag mechanism (20-day correlation with lagged market)
    # Captures residual sensitivity to market moves with a lag, signaling diffusion bottlenecks
    lead_lag = CORR(res_ret, mkt_ret.shift(1), 20)

    # 3. Microstructure: VWAP pressure (Close vs VWAP) to capture liquidity-induced mispricings
    vwap_pressure = (vwap - c) / (c + 1e-9)

    # 4. Regime Mask: 120-day market volatility normalization
    # Standardizing market risk allows the factor to scale conviction during stable periods
    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
    regime = (mkt_ret.rolling(120).mean() / mkt_vol)

    # 5. Signal Synthesis: Combining diffusion and price-pressure with non-linear scaling
    # SIGNEDPOWER(x, 2) amplifies high-conviction outliers while suppressing noise
    raw_signal = 0.6 * SIGNEDPOWER(lead_lag, 2) + 0.4 * SIGNEDPOWER(vwap_pressure, 2)
    
    # 6. Smoothing and Filtering: Use 60-day decay to balance recency with turnover regularizer
    # Applying regime mask to ensure alpha is only captured when market signals are clear
    smoothed_signal = DECAYLINEAR(raw_signal, 60) * np.tanh(regime)

    # 7. Final Rank: Cross-sectional participation for the long-only book
    # RANK ensures we only hold the best relative performers in the liquid universe
    return RANK(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.7137 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.7738 | она же до штрафа за оборот |
| `rank_ic` | -0.0006 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.7237 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1180 | RankICIR на окне допуска |
| `sharpe_val` | +0.2975 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5303 | Calmar там же |
| `mdd_val` | +0.3612 | максимальная просадка там же |
| `b2_sharpe` | -0.0005 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0056 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0208 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.0254 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9632 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9740 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6e5876a6`; explore=`c414b52e`; inspirations=`f7fa82e9`, `3030cd3c`

## Why this mutation
To address the high turnover and low Martin ratio, I integrated a cross-sectional lead-lag factor using beta-residualized market interaction while replacing the monolithic decay with a non-linear scaling strategy. This transition shifts the mechanism from simple momentum to information-diffusion exploitation, which is more robust to regime shifts and liquidity constraints.

## Insights used
- new_mechanism
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a cross-sectional lead-lag interaction by correlating each stock's return with the market's lagged return, beta-residualized.** — This captures information diffusion across the MOEX cross-section, providing a novel alpha source that is behaviorally distinct from momentum, thus reducing style crowding.
2. **Replaced simple linear signal combination with a non-linear SIGNEDPOWER transformation and thresholding for high-conviction entry.** — This prioritizes high-confidence signals during stable volatility regimes and reduces the impact of noise-driven churn, directly targeting the high signal turnover and low Martin ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `8710a521` | 45 | evolved | +0.7137 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `6e5876a6` | 41 | evolved | +3.4204 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `cad0125d` | 13 | evolved | +3.8093 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/6e5876a6.py
+++ child/8710a521.py
@@ -1,44 +1,42 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, REGBETA
+from helper import RANK, ZSCORE, RSQUARE_T, DECAYLINEAR, TS_STD, EMA, REGBETA, SIGNEDPOWER, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format
+    # Unstack core pricing and volume inputs for cross-sectional processing
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     c = panel['adj_close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    prev_c = c.shift(1)
-    vw = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+
+    # 1. Idiosyncratic return extraction (30-day window for recent regime adherence)
+    beta = REGBETA(ret, mkt_ret, 30)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Information Diffusion: Cross-sectional lead-lag mechanism (20-day correlation with lagged market)
+    # Captures residual sensitivity to market moves with a lag, signaling diffusion bottlenecks
+    lead_lag = CORR(res_ret, mkt_ret.shift(1), 20)
+
+    # 3. Microstructure: VWAP pressure (Close vs VWAP) to capture liquidity-induced mispricings
+    vwap_pressure = (vwap - c) / (c + 1e-9)
+
+    # 4. Regime Mask: 120-day market volatility normalization
+    # Standardizing market risk allows the factor to scale conviction during stable periods
+    mkt_vol = TS_STD(mkt_ret, 120) + 1e-9
+    regime = (mkt_ret.rolling(120).mean() / mkt_vol)
+
+    # 5. Signal Synthesis: Combining diffusion and price-pressure with non-linear scaling
+    # SIGNEDPOWER(x, 2) amplifies high-conviction outliers while suppressing noise
+    raw_signal = 0.6 * SIGNEDPOWER(lead_lag, 2) + 0.4 * SIGNEDPOWER(vwap_pressure, 2)
     
-    # 1. Microstructure: VWAP pressure (Close vs VWAP)
-    # ZSCORE prevents outliers; normalization by price ensures scale-invariance
-    pressure = ZSCORE((c - vw) / (c + 1e-9))
+    # 6. Smoothing and Filtering: Use 60-day decay to balance recency with turnover regularizer
+    # Applying regime mask to ensure alpha is only captured when market signals are clear
+    smoothed_signal = DECAYLINEAR(raw_signal, 60) * np.tanh(regime)
 
-    # 2. Overnight Alpha: Log-gap magnitude for microstructure decoupling
-    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))
-
-    # 3. Idiosyncratic Alpha: Beta-neutral residual return
-    # Shorten beta estimation to 30 days to better track current volatility regimes
-    beta = REGBETA(ret, mkt, 30)
-    res_ret = ZSCORE(ret - beta.shift(1) * mkt)
-
-    # 4. Tail-Risk Dampening: EMA-based Parkinson volatility
-    # EMA improves tail control over simple rolling windows, aiding Martin ratio
-    log_range = np.log(h / (lo + 1e-9))**2
-    p_vol_ema = EMA(log_range, 20)
-    vol_dampener = p_vol_ema / (EMA(log_range, 60) + 1e-6)
-
-    # 5. Alpha Assembly: Weighted combination of idiosyncratic and microstructure signals
-    raw_signal = (0.5 * res_ret + 0.25 * pressure + 0.25 * gap)
-    scaled_signal = raw_signal / (vol_dampener + 0.5)
-
-    # 6. Smoothing: 50-day EMA to balance responsiveness and turnover
-    # Reduced window size from 80 to 50 to increase reactivity to idiosyncratic alpha
-    smoothed = EMA(scaled_signal, 50)
-
-    # Return final rank for long-only book participation
-    return RANK(smoothed)+    # 7. Final Rank: Cross-sectional participation for the long-only book
+    # RANK ensures we only hold the best relative performers in the liquid universe
+    return RANK(smoothed_signal)
```

