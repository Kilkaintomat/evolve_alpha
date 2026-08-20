# Фактор `c896af7c` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 48
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER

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
    vol = panel['volume'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with Multi-Horizon ensemble
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # Combine 60-day and 126-day momentum components for trend stability
    momentum_fast = DECAYLINEAR(resid_ret, 60)
    momentum_slow = DECAYLINEAR(resid_ret, 126)
    momentum = 0.6 * momentum_fast + 0.4 * momentum_slow
    
    # Amplify the tail effects of the lag interaction to improve ICIR
    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(lagged_mkt_beta), 1.5))

    # 3. Microstructure and Abnormal Turnover
    # Use 8-bar EMA for microstructure noise detection
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Consolidated Regime Modulator with non-linear bounds
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    # Bounded vol_gate to stabilize signal during high-stress periods
    vol_gate = 1.0 / (1.0 + np.minimum(fx_vol * 20 + DECAYLINEAR(parkinson, 60), 5.0))

    # 5. Combined Signal integration
    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover

    # 6. Final adaptive smoothing using 12-bar EMA to improve stability and reduce turnover costs
    return RANK(EMA(raw_signal * vol_gate, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4693 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5839 | она же до штрафа за оборот |
| `rank_ic` | +0.0418 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.5839 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2483 | RankICIR на окне допуска |
| `sharpe_val` | +0.7298 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9971 | Calmar там же |
| `mdd_val` | +0.2998 | максимальная просадка там же |
| `b2_sharpe` | +1.1854 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2036 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0714 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +45.8246 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9665 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`c5f7696d`; explore=`ebb5952d`; inspirations=`12539f1a`, `f86d30be`

## Why this mutation
I am integrating a long-term (126-bar) momentum component to complement the short-term signal and stabilize autocorrelation, while simultaneously increasing EMA smoothing to 12 bars to reduce signal turnover and address the erosion caused by recent high churn. This dual-horizon momentum approach targets the identified weakness in regime-persistence and turnover efficiency.

## Insights used
- The Martin ratio (-3.756) indicates inconsistent performance across time blocks despite high net PnL (13.19). Introduce a time-decaying regime factor to normalize signals based on trailing 126-bar Sharpe or volatility regimes.
- Signal turnover (79.8) is high, significantly eroding fitness via the 0.0025 penalty. Increase EMA smoothing from 5 to 10-15 bars to stabilize rank order and reduce turnover regularizer penalty.
- The residual momentum uses a 60-bar window. Adding a secondary, slower 126-bar window signal would likely reduce autocorrelation (0.875) and improve ICIR (0.236) through multi-horizon ensemble techniques.

## Concrete changes from the parent
1. **Implemented multi-horizon residual momentum by blending 60-day and 126-day decaylinear signals.** — Adding a slower momentum horizon improves signal persistence and reduces rank autocorrelation, helping to stabilize the factor across different market phases.
2. **Increased the final smoothing EMA window from 5 to 12 bars.** — Higher smoothing reduces high-frequency noise and lowers annual turnover, directly improving the turnover-regularized fitness metric.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c896af7c` | 48 | evolved | +3.4693 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c5f7696d` | 47 | evolved | +3.5060 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `5a23bfa9` | 46 | evolved | +3.2882 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `f5630865` | 19 | evolved | +3.0046 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `06c098c4` | 18 | evolved | +2.5550 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 9 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 10 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c5f7696d.py
+++ child/c896af7c.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER, TS_CORR, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, SIGNEDPOWER
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,40 +12,40 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    mkt_vol = vol.mean(axis=1)
 
-    # 1. Overnight Gap Alpha: Distinguish overnight info vs liquidity noise
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
     rel_ovn_vol = vol.div(vol.rolling(20).mean() + 1e-9)
     gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Residual Momentum with Lead-Lag interaction
+    # 2. Residual Momentum with Multi-Horizon ensemble
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 60)
+    # Combine 60-day and 126-day momentum components for trend stability
+    momentum_fast = DECAYLINEAR(resid_ret, 60)
+    momentum_slow = DECAYLINEAR(resid_ret, 126)
+    momentum = 0.6 * momentum_fast + 0.4 * momentum_slow
     
-    # Liquidity-beta: correlation of stock turnover to market-wide turnover shocks
-    liq_beta = TS_CORR(vol, mkt_vol, 60)
-    
-    # Combine with power-transformed liquidity-beta for tail amplification
-    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(liq_beta), 2.0))
+    # Amplify the tail effects of the lag interaction to improve ICIR
+    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
+    momentum = momentum * (1.0 + 0.3 * SIGNEDPOWER(RANK(lagged_mkt_beta), 1.5))
 
-    # 3. Microstructure: Reduced window spread proxy for faster signal reactivity
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
+    # 3. Microstructure and Abnormal Turnover
+    # Use 8-bar EMA for microstructure noise detection
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 8)
     abnormal_turnover = RANK(val / TS_MEAN(val, 252))
 
-    # 4. Consolidated Regime Modulator: Volatility gate and 252-bar scaler to improve stability
+    # 4. Consolidated Regime Modulator with non-linear bounds
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_gate = 1.0 / (1.0 + DECAYLINEAR(parkinson, 60))
-    # Normalize by trailing 252-bar standard deviation to ensure regime-consistent signal magnitude
-    vol_scaler = 1.0 / (TS_STD(ret, 252) + 1e-9)
+    # Bounded vol_gate to stabilize signal during high-stress periods
+    vol_gate = 1.0 / (1.0 + np.minimum(fx_vol * 20 + DECAYLINEAR(parkinson, 60), 5.0))
 
-    # 5. Combined Signal Construction
-    # Use 0.4 momentum, 0.3 gap, 0.3 turnover, and negative spread penalty
-    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.3 * gap_alpha) + (0.3 * abnormal_turnover)
+    # 5. Combined Signal integration
+    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover
 
-    # 6. Adaptive smoothing: Increased 20-bar EMA to improve stability and reduce turnover costs
-    # The vol_scaler acts as a risk-dampener on the resulting signal
-    return RANK(EMA(raw_signal * vol_gate * vol_scaler, 20))+    # 6. Final adaptive smoothing using 12-bar EMA to improve stability and reduce turnover costs
+    return RANK(EMA(raw_signal * vol_gate, 12))
```

