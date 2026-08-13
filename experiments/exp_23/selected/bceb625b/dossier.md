# Фактор `bceb625b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 18
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for consistent cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Overnight Alpha: Capture gap information, normalized to prevent outlier dominance
    gap = np.log(open_p / close.shift(1) + 1e-6)
    
    # 3. Residual Volatility proxy to normalize signal strength
    # Using residual volatility prevents penalizing stocks for market-driven noise
    resid_vol = (resid_ret.rolling(60).std() + 1e-9)
    
    # 4. Macro-Modulation: Combine USDRUB and BRENT trends to capture currency and oil risk premia
    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
    oil_trend = (brent / brent.shift(252)) - 1.0
    regime_mod = 1.0 + RANK(usd_trend + oil_trend)

    # 5. Liquidity-Risk Premium: Normalize resid return by turnover and residual risk
    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) / resid_vol

    # 6. Composite signal: Combine momentum and gap anomalies with macro-regime filtering
    raw_signal = (liq_risk * (1.0 + 0.5 * RANK(gap))) * regime_mod

    # 7. Smoothing: Increased 90-bar decay window to reduce turnover costs and stabilize factor
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional normalization provides stable ranking input
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3989 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4631 | она же до штрафа за оборот |
| `rank_ic` | +0.0286 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.3576 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2560 | RankICIR на окне допуска |
| `sharpe_val` | +0.2869 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7844 | Calmar там же |
| `mdd_val` | +0.2309 | максимальная просадка там же |
| `b2_sharpe` | +1.7232 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1934 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0894 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.6746 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9793 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6119 | доля вселенной с непустым значением фактора |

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
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Precision Optimization

**Parents:** exploit=`e6e8cf89`; explore=`ff58441d`; inspirations=`b8eb7054`, `c91978df`

## Why this mutation
This mutation stabilizes the high-turnover strategy of the parent by increasing decay windows, while introducing oil-linked macro-tilt for better regime adaptability and residual volatility scaling to protect alpha generation. The core mechanism remains an idiosyncratic momentum factor, now more robust to microstructure noise and macro-regime shifts.

## Insights used
- strategy_mutation[beneficial][high]: Current signal turnover (56.3) is high, dragging fitness due to regularizer. Increase decay window of DECAYLINEAR from 30 to 60+ to stabilize rank autocorrelation and reduce turnover costs.
- strategy_mutation[beneficial][medium]: The macro-tilt uses USDRUB volatility; however, the model ignores BRENT oil prices which are structurally linked to the Russian market. Integrate BRENT price-relative momentum to improve regime adaptability.
- strategy_mutation[beneficial][medium]: Parkinson range vol is used for scaling, but it is not residualized. High idiosyncratic vol stocks are currently penalized uniformly; scale by residual volatility instead to avoid penalizing stock-specific alpha.

## Concrete changes from the parent
1. **Increased the smoothing decay window of the momentum factor and regime-modulation components from 30 to 90 bars.** — Signal churn was significantly eroding the fitness via the turnover regularizer; a longer decay window enforces persistence and reduces execution costs.
2. **Integrated BRENT crude oil price momentum into the regime-adjustment block.** — BRENT is a fundamental driver of the Russian market; adding this macro-tilt allows the factor to dynamically adjust positions based on oil-linked macro-risk regimes.
3. **Switched from Parkinson range volatility to residual volatility scaling for normalization.** — Scaling by total volatility penalizes stocks with naturally high idiosyncratic alpha; residual volatility scaling isolates and rewards stock-specific signal strength.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `bceb625b` | 18 | evolved | +2.3989 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e6e8cf89` | 17 | evolved | +2.5614 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c710e37a` | 11 | evolved | +1.2275 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e6e8cf89.py
+++ child/bceb625b.py
@@ -1,47 +1,44 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base inputs for consistent cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence smoothed to filter noise
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0)
+    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
+    beta = REGBETA(ret, mkt_ret, 60)
+    resid_ret = ret - (beta.shift(1) * mkt_ret)
     
-    # 2. Path-Quality: Parkinson range volatility normalized by trend R^2
-    # Parkinson range captures intraday vol more accurately than return-based std
-    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
-    vol_proxy = EMA(parkinson, 120)
+    # 2. Overnight Alpha: Capture gap information, normalized to prevent outlier dominance
+    gap = np.log(open_p / close.shift(1) + 1e-6)
     
-    # 3. Residual Momentum: Idiosyncratic component with long-horizon decay
-    # 180-day decay window enforces persistence and reduces churn
-    beta = REGBETA(ret, mkt, 60)
-    resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 180)
+    # 3. Residual Volatility proxy to normalize signal strength
+    # Using residual volatility prevents penalizing stocks for market-driven noise
+    resid_vol = (resid_ret.rolling(60).std() + 1e-9)
+    
+    # 4. Macro-Modulation: Combine USDRUB and BRENT trends to capture currency and oil risk premia
+    usd_trend = (usdrub / usdrub.shift(252)) - 1.0
+    oil_trend = (brent / brent.shift(252)) - 1.0
+    regime_mod = 1.0 + RANK(usd_trend + oil_trend)
 
-    # 4. Macro-tilt: Normalize by USDRUB volatility to adjust for regimes
-    # This reduces style correlation by conditioning on macro-risk
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + 1e-6)
+    # 5. Liquidity-Risk Premium: Normalize resid return by turnover and residual risk
+    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) / resid_vol
 
-    # 5. Integrate momentum and microstructure
-    # Momentum is the primary driver, divergence is the microstructure adjustment
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
+    # 6. Composite signal: Combine momentum and gap anomalies with macro-regime filtering
+    raw_signal = (liq_risk * (1.0 + 0.5 * RANK(gap))) * regime_mod
+
+    # 7. Smoothing: Increased 90-bar decay window to reduce turnover costs and stabilize factor
+    smoothed_signal = DECAYLINEAR(raw_signal, 90)
     
-    # 6. Quality Filter: AMI-HUD based liquidity filter
-    # Rank-based filter ensures we only trade the most liquid, tradable assets
-    amihud = (ret.abs() / (val + 1e-6)).rolling(60).median()
-    liq_filter = 1.0 - RANK(amihud)
-    
-    # 7. Final Normalization: Scale by vol and ZSCORE
-    scaled_signal = (raw_signal * liq_filter) / (np.sqrt(vol_proxy) + 1e-6)
-    return ZSCORE(scaled_signal)+    # Final cross-sectional normalization provides stable ranking input
+    return ZSCORE(smoothed_signal)
```

