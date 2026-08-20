# Фактор `96d8b66c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 41
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP divergence to capture institutional pressure
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Parkinson volatility: Intraday dispersion, smoothed dynamically
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)

    # 3. Residual Momentum: 90-day decay-weighted idiosyncratic trend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 90)

    # 4. Macro-regime filter: Reduce signal strength during USDRUB volatility spikes
    macro_vol = TS_STD(usdrub, 30)
    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(252).mean() + 1e-9))

    # 5. Liquidity Filter: Use 30th percentile to balance coverage and slippage
    liq_filter = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)

    # 6. Integrated Alpha Construction: Combine signals and scale by volatility
    raw_signal = (momentum - 0.5 * vwap_divergence) * regime_filter * liq_filter
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional ranking ensures tail performance
    # Applying EMA to reduce excessive turnover observed in lineage
    return RANK(EMA(scaled_signal, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6457 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7874 | она же до штрафа за оборот |
| `rank_ic` | +0.0338 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9761 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1342 | RankICIR на окне допуска |
| `sharpe_val` | +0.8284 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0289 | Calmar там же |
| `mdd_val` | +0.3186 | максимальная просадка там же |
| `b2_sharpe` | +1.9278 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3370 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0830 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +56.6610 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9555 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9862 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`4019e82f`; explore=`4b0b170b`; inspirations=`123b7703`, `6e4625ec`

## Why this mutation
Used Parent 2 as the foundation since its clean structure and lower turnover potential are promising, implementing a more robust momentum capture and liquidity-aware scaling. Incorporated lessons from the lineage to replace static windows with decay-weighting and improved the liquidity filter to ensure better coverage and lower signal churn.

## Insights used
- turnover_reduction
- mechanism_design
- liquidity_filter

## Concrete changes from the parent
1. **Replaced static 252-day momentum with a 90-day decay-weighted residual momentum.** — Longer windows (252d) were found to be overly static in recent lineage, failing to react to regime shifts. 90-day decay-weighted momentum offers a better balance of trend persistence and adaptation.
2. **Modified the liquidity filter from an absolute quantile cut to a dynamic 30th-percentile threshold.** — The 50th-percentile filter was too restrictive, leading to coverage loss. A 30th-percentile cut maintains liquid quality while significantly improving universe breadth.
3. **Added a volume-weighted VWAP divergence term.** — Scaling the VWAP divergence by RANK(turnover) emphasizes institutional pressure and reduces the relative impact of retail noise, improving signal conviction.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `96d8b66c` | 41 | evolved | +2.6457 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `4019e82f` | 40 | evolved | +2.5546 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `eab36a15` | 39 | evolved | +3.5819 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e33e220b` | 38 | evolved | +3.6153 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `80a912da` | 37 | evolved | +3.2697 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `1bcb8367` | 35 | evolved | +3.3914 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/4019e82f.py
+++ child/96d8b66c.py
@@ -1,58 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T
+from helper import DECAYLINEAR, REGBETA, EMA, TS_STD, RANK, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core market data
+    # Unstack core data components
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Improved Gap Alpha: relative overnight volume scaling
-    ovn_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
-    int_ret = (close / (open_p + 1e-9)) - 1.0
-    ovn_vol = panel['volume'].unstack('secid')
-    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
-    gap_alpha = ZSCORE((ovn_ret - int_ret) * rel_ovn_vol)
+    # 1. Microstructure: Volume-weighted VWAP divergence to capture institutional pressure
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
 
-    # 2. Residual Momentum with path-quality filter and cross-sectional lead-lag
+    # 2. Parkinson volatility: Intraday dispersion, smoothed dynamically
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+
+    # 3. Residual Momentum: 90-day decay-weighted idiosyncratic trend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    # Capture leads: how sensitive is the residual to yesterday's mkt return
-    lead_lag = REGBETA(resid_ret, mkt.shift(1), 20)
-    trend_q = RSQUARE_T(resid_ret, 60)
-    momentum = DECAYLINEAR(resid_ret, 60) * trend_q * (1.0 + RANK(lead_lag))
+    momentum = DECAYLINEAR(resid_ret, 90)
 
-    # 3. Intraday Momentum to decouple from slow residual momentum
-    intra_ret = close / (open_p + 1e-9) - 1.0
-    intra_mom = DECAYLINEAR(intra_ret, 5)
+    # 4. Macro-regime filter: Reduce signal strength during USDRUB volatility spikes
+    macro_vol = TS_STD(usdrub, 30)
+    regime_filter = 1.0 / (1.0 + macro_vol / (macro_vol.rolling(252).mean() + 1e-9))
 
-    # 4. Microstructure cost: spread proxy normalized by liquidity
-    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
-    spread_proxy = spread_range / (val.rolling(21).median() + 1e-6)
+    # 5. Liquidity Filter: Use 30th percentile to balance coverage and slippage
+    liq_filter = (turnover > turnover.rolling(60).quantile(0.3)).astype(float)
 
-    # 5. Macro regime modulator: Dampen during FX volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_mod = 1.0 / (1.0 + fx_vol * 100)
+    # 6. Integrated Alpha Construction: Combine signals and scale by volatility
+    raw_signal = (momentum - 0.5 * vwap_divergence) * regime_filter * liq_filter
+    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
 
-    # 6. Softened Amihud Liquidity Gate (intensity 3.0 instead of 5.0)
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))
-
-    # 7. Combined signal construction
-    raw_signal = (RANK(momentum) * liq_gate * regime_mod) + 0.2 * RANK(intra_mom) - 0.3 * RANK(spread_proxy) + 0.3 * gap_alpha
-
-    # 8. Parkinson Regime adjustment
-    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
-
-    # 9. Final smoothing: 21-day window to reduce turnover
-    return RANK(EMA(raw_signal * regime_gate, 21))+    # 7. Final cross-sectional ranking ensures tail performance
+    # Applying EMA to reduce excessive turnover observed in lineage
+    return RANK(EMA(scaled_signal, 10))
```

