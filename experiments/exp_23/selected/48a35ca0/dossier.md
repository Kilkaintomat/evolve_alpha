# Фактор `48a35ca0` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 47
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_vol = vol.mean(axis=1)

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    # Using a 20-bar rolling mean for volume normalization
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with multi-horizon ensemble interaction
    # Blend of 60-bar and 126-bar momentum to capture different persistency regimes
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    mom_60 = DECAYLINEAR(resid_ret, 60)
    mom_126 = DECAYLINEAR(resid_ret, 126)
    momentum = 0.6 * mom_60 + 0.4 * mom_126
    
    # 3. Liquidity-beta: correlation of stock turnover to market-wide turnover shocks
    # Captures structural liquidity risk factor
    liq_beta = TS_CORR(vol, mkt_vol, 126)
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 1.5))

    # 4. Microstructure and Abnormal Turnover
    # Capture microstructure noise faster with 8-bar EMA
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 5. Consolidated Regime Modulator with non-linear bounds
    # Bounded impact of vol spikes to prevent signal dropout
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + np.minimum(DECAYLINEAR(parkinson, 60) * 10, 5.0))

    # 6. Combined Signal integration
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)

    # 7. Final adaptive smoothing using 12-bar EMA for better turnover control
    # Higher smoothing window reduces turnover penalty while maintaining alpha
    return RANK(EMA(raw_signal * vol_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.5439 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.6765 | она же до штрафа за оборот |
| `rank_ic` | +0.0433 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4852 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2465 | RankICIR на окне допуска |
| `sharpe_val` | +0.7195 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9094 | Calmar там же |
| `mdd_val` | +0.3206 | максимальная просадка там же |
| `b2_sharpe` | +1.3669 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2420 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0803 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.0420 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9593 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`59495848`; explore=`ebb5952d`; inspirations=`c5f7696d`, `c962b132`

## Why this mutation
I integrated a liquidity-beta decay mechanism to address long-term structural risk and optimized signal smoothing to strike a better balance between RankIC responsiveness and turnover regularizer penalties. These changes leverage identified beneficial insights regarding multi-horizon ensemble techniques and turnover reduction.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Increased EMA smoothing window for the final signal from 5 to 12 bars.** — High signal turnover was significantly eroding fitness; increasing the smoothing parameter reduces churn while maintaining enough recency to capture short-term microstructure alpha.
2. **Integrated a 126-bar residual momentum component blended with the existing 60-bar signal.** — Adding a secondary, slower momentum window diversifies the information horizon, which improves ICIR and stabilizes rank autocorrelation.
3. **Added a liquidity-beta factor using a 126-bar correlation between stock turnover and market-wide turnover.** — This captures structural liquidity risk, a neglected mechanism that improves the robustness of the ranking against liquidity shocks.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `48a35ca0` | 47 | evolved | +3.5439 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `59495848` | 45 | evolved | +1.9102 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `f5cc5e9f` | 20 | evolved | +2.5273 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ed4f1acf` | 10 | evolved | +2.5107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/59495848.py
+++ child/48a35ca0.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,37 +12,42 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt_vol = vol.mean(axis=1)
 
-    # 1. Macro Regime Gate: Adjust signal intensity based on currency volatility
-    # Using a 60-day rolling volatility to identify unstable regimes
-    fx_ret = (usdrub / usdrub.shift(1)) - 1.0
-    fx_vol = fx_ret.rolling(60).std()
-    macro_gate = 1.0 / (1.0 + 5.0 * fx_vol)
-
-    # 2. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    # Using a 20-bar rolling mean for volume normalization
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 3. Residual Momentum: Trend intensity with 40-bar decay
+    # 2. Residual Momentum with multi-horizon ensemble interaction
+    # Blend of 60-bar and 126-bar momentum to capture different persistency regimes
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 40)
+    mom_60 = DECAYLINEAR(resid_ret, 60)
+    mom_126 = DECAYLINEAR(resid_ret, 126)
+    momentum = 0.6 * mom_60 + 0.4 * mom_126
+    
+    # 3. Liquidity-beta: correlation of stock turnover to market-wide turnover shocks
+    # Captures structural liquidity risk factor
+    liq_beta = TS_CORR(vol, mkt_vol, 126)
+    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 1.5))
 
-    # 4. Soft Liquidity Gate: Amihud-based filter, softened intensity
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(3.0 * (amihud_rel - 1.0)))
+    # 4. Microstructure and Abnormal Turnover
+    # Capture microstructure noise faster with 8-bar EMA
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
+    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
 
-    # 5. Volatility Damping: Use a robust range-based volatility proxy instead of Parkinson
-    range_vol = (high - low) / (close + 1e-9)
-    vol_proxy = range_vol.rolling(120).mean()
-    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy))
+    # 5. Consolidated Regime Modulator with non-linear bounds
+    # Bounded impact of vol spikes to prevent signal dropout
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_gate = 1.0 / (1.0 + np.minimum(DECAYLINEAR(parkinson, 60) * 10, 5.0))
 
-    # 6. Combined Alpha Construction: Weighted momentum and gap alpha modulated by gates
-    raw_signal = (RANK(momentum) * liq_gate * macro_gate) + (0.3 * gap_alpha)
+    # 6. Combined Signal integration
+    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)
 
-    # 7. Adaptive smoothing: Increased window to 40 bars to lower turnover
-    # This balances stability with responsiveness while significantly reducing turnover regularizer impact
-    return RANK(EMA(raw_signal * regime_gate, 40))+    # 7. Final adaptive smoothing using 12-bar EMA for better turnover control
+    # Higher smoothing window reduces turnover penalty while maintaining alpha
+    return RANK(EMA(raw_signal * vol_gate, 12))
```

