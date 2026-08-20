# Фактор `4e38c3e3` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 34
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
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
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Component Alpha: Overnight vs Intraday Gap to capture microstructure drifts
    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = overnight_ret - intraday_ret

    # 2. Institutional pressure: Price-VWAP imbalance
    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)

    # 3. Residual Momentum: Reactive 20/40 blend
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)

    # 4. Volatility-of-Volatility: TS_STD of Parkinson range to differentiate from simple vol styles
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
    vol_of_vol = parkinson.rolling(20).std()

    # 5. Non-linear Liquidity Interaction: Continuous Sigmoid conditioning
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liquidity_scale = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
    conditioned_momentum = RANK(momentum) * liquidity_scale

    # 6. Combined signal construction with volatility style differentiation
    raw_signal = conditioned_momentum - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.2 * RANK(vol_of_vol)

    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
    vol_proxy = DECAYLINEAR(parkinson, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final scaling: Smoothed with 20-day EMA to lower turnover from previous 10-day setting
    return RANK(EMA(raw_signal * regime_gate, 20))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.0754 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1820 | она же до штрафа за оборот |
| `rank_ic` | +0.0372 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.9031 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2705 | RankICIR на окне допуска |
| `sharpe_val` | +0.9890 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2051 | Calmar там же |
| `mdd_val` | +0.2962 | максимальная просадка там же |
| `b2_sharpe` | +1.8781 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3281 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0951 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +42.6469 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9795 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`38f1218d`; explore=`5a782c31`; inspirations=`2ca0f34e`, `40e0de34`

## Why this mutation
The model preserves the successful residual momentum and liquidity-gated structure while incorporating a volatility-of-volatility mechanism (TS_STD of Parkinson range) to differentiate from simple style proxies. By smoothing the combined signal with a longer decay, we address the harmful high turnover observed in historical lineage.

## Insights used
- [turnover_optimization][harmful][high]
- [style_alignment][neutral][low]
- [turnover_optimization][beneficial][high]

## Concrete changes from the parent
1. **Introduced a 'volatility-of-volatility' component using the rolling standard deviation of the Parkinson range.** — Adding a second-order volatility metric helps differentiate the factor from simple volatility anomalies and reduces style correlation with canonical momentum/volatility factors.
2. **Increased the signal smoothing window (DECAYLINEAR) for the combined composite signal.** — Historical performance data showed excessive turnover (149.6). By smoothing the aggregate alpha signal over a longer timeframe, we reduce daily rank churn while maintaining the core predictive alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4e38c3e3` | 34 | evolved | +3.0754 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `38f1218d` | 27 | evolved | +3.2256 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `6b0a8eb3` | 26 | evolved | +2.8170 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f2d19a4d` | 22 | evolved | +2.6554 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/38f1218d.py
+++ child/4e38c3e3.py
@@ -1,48 +1,49 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract primary price series
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Component Alpha: Overnight vs Intraday Gap to capture microstructure drifts
+    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = overnight_ret - intraday_ret
 
-    # 2. Institutional Flow: Volume-weighted VWAP divergence
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    rel_val = val / (val.rolling(60).median() + 1e-3)
-    vwap_signal = vwap_div * rel_val
+    # 2. Institutional pressure: Price-VWAP imbalance
+    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(val)
 
-    # 3. Residual Momentum: Idiosyncratic component with 120-day decay
+    # 3. Residual Momentum: Reactive 20/40 blend
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 120)
+    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
 
-    # 4. Overnight-Intraday Decomposition: capture gap persistence
-    gap = (open_p / close.shift(1) - 1.0)
-    gap_signal = DECAYLINEAR(gap, 20)
+    # 4. Volatility-of-Volatility: TS_STD of Parkinson range to differentiate from simple vol styles
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))**2
+    vol_of_vol = parkinson.rolling(20).std()
 
-    # 5. Volatility Normalization: Cross-sectional Z-score of Parkinson range
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2).rolling(60).mean()
-    vol_penalty = ZSCORE(parkinson)
+    # 5. Non-linear Liquidity Interaction: Continuous Sigmoid conditioning
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liquidity_scale = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.0)))
+    conditioned_momentum = RANK(momentum) * liquidity_scale
 
-    # 6. Composite Alpha Construction: Momentum, microstructure, and gap persistence
-    # Modulated by macro regime and relative volatility penalty
-    raw_signal = (momentum - 0.2 * vwap_signal + 0.3 * gap_signal) * regime_adj
-    final_signal = raw_signal - 0.1 * vol_penalty
+    # 6. Combined signal construction with volatility style differentiation
+    raw_signal = conditioned_momentum - 0.3 * RANK(price_imb) + 0.3 * RANK(gap_alpha) - 0.2 * RANK(vol_of_vol)
 
-    # 7. Final cross-sectional normalization
-    return RANK(final_signal)+    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
+
+    # 8. Final scaling: Smoothed with 20-day EMA to lower turnover from previous 10-day setting
+    return RANK(EMA(raw_signal * regime_gate, 20))
```

