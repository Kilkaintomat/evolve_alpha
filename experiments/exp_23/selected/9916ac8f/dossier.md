# Фактор `9916ac8f` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean())
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    # Lead-Lag: correlate residual ret with lagged market return to capture information diffusion
    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))

    # 3. Microstructure and Liquidity Gating
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 4. Regime Modulators
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 30)
    
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 - RANK(vol_proxy * turnover_weight)

    # 5. Combined Signal with lead-lag momentum, liquidity and volatility gates
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha

    # 6. Final adaptive smoothing using 10-bar EMA to improve recency sensitivity
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4692 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5967 | она же до штрафа за оборот |
| `rank_ic` | +0.0377 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +7.0590 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3231 | RankICIR на окне допуска |
| `sharpe_val` | +0.8186 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1876 | Calmar там же |
| `mdd_val` | +0.2535 | максимальная просадка там же |
| `b2_sharpe` | +0.7953 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1224 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1210 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +50.9972 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9559 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`beb40656`; explore=`b0f0d55b`; inspirations=`15b90b7b`, `f39c5d53`

## Why this mutation
I am strengthening the signal by integrating a lead-lag cross-sectional interaction (resid_ret vs lagged market) to address the performance-gap and using a dynamic 10-day EMA to improve recency responsiveness. These changes specifically target the identified sluggishness of the previous signal while maintaining structural integrity.

## Insights used
- strategy_mutation
- turnover_reduction

## Concrete changes from the parent
1. **Integrated a lead-lag cross-sectional interaction between stock residual returns and lagged market returns to capture predictive information from market-wide information diffusion.** — Residual returns that correlate with previous market movements often indicate delayed reaction to systematic information, improving the alpha's predictive signal strength.
2. **Replaced the 21-bar DECAYLINEAR final smoothing with a 10-bar EMA to improve signal recency and reactivity.** — The 21-bar window was found to be too sluggish; a 10-bar EMA better balances recency-weighted RankICIR with the need for turnover control.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `9916ac8f` | 44 | evolved | +3.4692 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `beb40656` | 43 | evolved | +2.3688 | LLM Mutation: rewrite \| MultiModelRouter |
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
--- parent/beb40656.py
+++ child/9916ac8f.py
@@ -1,10 +1,10 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Extract panel data
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
@@ -12,36 +12,40 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    rel_ovn_vol = vol.div(vol.rolling(20).mean())
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Flow Alpha: Abnormal volume and VWAP-divergence
-    # Captured via price-vwap imbalance times relative volume
-    rel_vol = val / val.rolling(20).mean()
-    price_imb = (close / (vwap + 1e-9) - 1.0) * rel_vol
-    flow_alpha = DECAYLINEAR(price_imb, 20)
-
-    # 3. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
+    # 2. Residual Momentum with Lead-Lag interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 40)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    # Lead-Lag: correlate residual ret with lagged market return to capture information diffusion
+    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
+    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))
 
-    # 4. Liquidity Gate: Softened sigmoid (k=4) reduces turnover compared to k=8
+    # 3. Microstructure and Liquidity Gating
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 5. Regime Adjustment: Smooth damping
+    # 4. Regime Modulators
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 30)
+    
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 40)
-    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 - RANK(vol_proxy * turnover_weight)
 
-    # 6. Combined Alpha Construction: Weighted momentum, microstructure and flow
-    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha) - 0.3 * RANK(flow_alpha)
+    # 5. Combined Signal with lead-lag momentum, liquidity and volatility gates
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha
 
-    # 7. Final adaptive smoothing: Increased to 20 bars to improve persistence/autocorrelation
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 20))+    # 6. Final adaptive smoothing using 10-bar EMA to improve recency sensitivity
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

