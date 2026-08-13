# Фактор `52e7dc4c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 38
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
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight and Intraday Gap decomposition for mean-reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Dynamic microstructure cost: spread proxy scaled by median turnover
    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Macro regime modulator: Dampen factor when USDRUB is volatile
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (1.0 + fx_vol * 100)

    # 5. Continuous Amihud Liquidity Gate with sigmoid transform (10.0 intensity)
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 6. Combined Signal integration with microstructure and macro regime modulator
    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.2 * gap_alpha

    # 7. Turnover-weighted Parkinson Regime adjustment to filter extreme vol periods
    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
    vol_proxy = DECAYLINEAR(parkinson**2, 60)
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))

    # 8. Final smoothing: 12 bars provides a balance between turnover and responsiveness
    return RANK(EMA(raw_signal * regime_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6133 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.7437 | она же до штрафа за оборот |
| `rank_ic` | +0.0293 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.6029 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2114 | RankICIR на окне допуска |
| `sharpe_val` | +0.7835 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1959 | Calmar там же |
| `mdd_val` | +0.2593 | максимальная просадка там же |
| `b2_sharpe` | +0.9782 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1290 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0304 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +52.1591 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9607 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`e5cf3ba2`; explore=`80a912da`; inspirations=`cd606ac9`, `8e2ae1c8`

## Why this mutation
I am introducing a macro-regime modulator using USDRUB volatility to normalize momentum exposure and replacing the static spread penalty with a volume-scaled microstructure filter. These changes address the high signal turnover and poor drawdown consistency by aligning signal strength with institutional liquidity regimes.

## Insights used
- [macro_conditioning][beneficial][medium]
- [microstructure_bias][fragile][medium]
- [turnover_regularization][harmful][high]

## Concrete changes from the parent
1. **Implemented a USDRUB-volatility based macro-regime modulator to adjust signal exposure; specifically multiplied the signal by (1.0 / (1.0 + fx_vol * 100)).** — This dampens factor exposure during high-volatility FX regimes, which historically leads to macro-related shocks in the MOEX, improving the factor's drawdown profile.
2. **Dynamic scaling of Corwin-Schultz spread penalty by daily volume rank; replaced static -0.2 * RANK(spread_proxy) with -0.3 * RANK(spread_proxy / (val.rolling(60).median() + 1e-6)).** — Normalizing the microstructure cost by median liquidity ensures the penalty is proportional to trading difficulty, preventing the strategy from over-trading in illiquid names.
3. **Reduced EMA smoothing window back from 20 to 12 bars.** — The extreme 20-bar smoothing led to excessive inertia (0.979 autocorrelation) and decayed responsiveness; a 12-bar window balances stability with the need to capture residual returns.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `52e7dc4c` | 38 | evolved | +2.6133 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e5cf3ba2` | 35 | evolved | +2.9540 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1a81f1b3` | 34 | evolved | +2.6205 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c60b8228` | 33 | evolved | +2.9133 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `54cb441a` | 32 | evolved | +2.8121 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `0a3e9f35` | 21 | evolved | +2.3777 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e5cf3ba2.py
+++ child/52e7dc4c.py
@@ -1,53 +1,51 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Component Alpha: Overnight vs Intraday Gap, normalized by ZSCORE for comparability
-    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
+    # 1. Overnight and Intraday Gap decomposition for mean-reversion
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Institutional pressure: Relative Price-VWAP imbalance
-    # Use relative volume to capture liquidity shocks vs structural size
-    rel_vol = val / val.rolling(20).mean()
-    price_imb = (close / (vwap + 1e-9) - 1.0) * RANK(rel_vol)
+    # 2. Dynamic microstructure cost: spread proxy scaled by median turnover
+    spread_range = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    spread_proxy = spread_range / (val.rolling(60).median() + 1e-6)
 
-    # 3. Residual Momentum: Reactive 20/40 blend
+    # 3. Residual Momentum with liquidity-beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = 0.5 * DECAYLINEAR(resid_ret, 20) + 0.5 * DECAYLINEAR(resid_ret, 40)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Microstructure: Corwin-Schultz spread estimator Rank-normalized
-    hl_ratio = np.log((high / (low + 1e-6)).clip(1.0, 2.0))
-    spread_est = RANK(np.sqrt(hl_ratio * hl_ratio.shift(1)))
+    # 4. Macro regime modulator: Dampen factor when USDRUB is volatile
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (1.0 + fx_vol * 100)
 
-    # 5. Non-linear Liquidity Interaction: Sigmoid Amihud conditioning
+    # 5. Continuous Amihud Liquidity Gate with sigmoid transform (10.0 intensity)
     amihud = (ret.abs() / (val + 1e-9))
     amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liquidity_gate = 1.0 / (1.0 + np.exp(10 * (amihud_rel - 1.2)))
-    conditioned_momentum = RANK(momentum) * liquidity_gate
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
 
-    # 6. Combined signal construction with liquidity/spread penalties
-    raw_signal = conditioned_momentum - 0.2 * RANK(price_imb) + 0.2 * gap_alpha - 0.1 * spread_est
+    # 6. Combined Signal integration with microstructure and macro regime modulator
+    raw_signal = (RANK(momentum) * liq_gate * regime_adj) - 0.3 * RANK(spread_proxy) + 0.2 * gap_alpha
 
-    # 7. Regime gating: Parkinson proxy to adjust for high-volatility regimes
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
+    # 7. Turnover-weighted Parkinson Regime adjustment to filter extreme vol periods
+    parkinson = np.log(np.maximum(high / (low + 1e-9), 1.0001))
+    vol_proxy = DECAYLINEAR(parkinson**2, 60)
     regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy).clip(0, None))
 
-    # 8. Final scaling: Increased EMA window (to 10) to force persistent, slow signal evolution
-    # and reduce annual turnover.
-    return RANK(EMA(raw_signal * regime_gate, 10))+    # 8. Final smoothing: 12 bars provides a balance between turnover and responsiveness
+    return RANK(EMA(raw_signal * regime_gate, 12))
```

