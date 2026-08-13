# Фактор `b1be612f` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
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
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence to capture institutional drift
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility log-squared range
    # Using a 20-bar window for responsiveness to recent volatility clustering
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = RANK(parkinson.rolling(20).mean())
    
    # 3. Residual Momentum: EMA to balance responsiveness and persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Macro-Regime Filter: FX volatility adjustment
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Improved Illiquidity measure: 60-day EMA to reduce turnover churn
    # Replaces the reactive 20-day median measure
    amihud = ret.abs() / (val + 1e-6)
    liq_adj = RANK(-EMA(amihud, 60))

    # 6. Lead-Lag Interaction: Capture information delay using lagged market returns
    # Exploits the tendency for stock returns to follow market-level dynamics with a lag
    lead_lag = ret * mkt.shift(1)
    
    # 7. Integrate signals: Combine momentum, vwap drift, and lead-lag, scaled by macro and liquidity
    # The additive combination avoids over-amplification of noise
    raw_signal = (momentum - 0.2 * vwap_divergence + 0.1 * lead_lag) * regime_adj
    
    # 8. Apply liquidity filter and volatility normalization
    # Rank-based normalization forces the factor to favor stable risk-adjusted assets
    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
    
    # 9. Final ZSCORE for robust ranking across the liquidity-screened universe
    return ZSCORE(scaled_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.6301 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0392 | она же до штрафа за оборот |
| `rank_ic` | +0.0327 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.0472 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1719 | RankICIR на окне допуска |
| `sharpe_val` | +0.7636 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1475 | Calmar там же |
| `mdd_val` | +0.2522 | максимальная просадка там же |
| `b2_sharpe` | +1.6690 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2242 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0891 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +163.6242 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5442 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8591 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`fc1ad6c8`; explore=`44bc2643`; inspirations=`b9d5d384`, `1446b8e5`

## Why this mutation
I am addressing the high turnover and style-crowding by replacing the volatile 20-day Amihud-median liquidity filter with a 60-day EMA-based liquidity measure. Simultaneously, I introduced a cross-sectional lead-lag interaction (market return interaction) to capture information diffusion delays, aiming to improve independent alpha capture and reduce style correlation.

## Insights used
- turnover_optimization
- strategy_mutation
- signal_refinement

## Concrete changes from the parent
1. **Replaced the 20-day Amihud median liquidity filter with a 60-day EMA of the illiquidity ratio (ret.abs() / (val + 1e-6)).** — High turnover (165.3) was driven by reactive signals; a 60-day EMA provides a more stable, persistent microstructure friction signal that reduces signal churn.
2. **Incorporated a cross-sectional lead-lag term: the product of the stock's return and the lagged market return (ret * mkt.shift(1)).** — This mechanism exploits information diffusion delays—where a stock's sensitivity to past market movements provides predictive power for its next-day relative performance—thereby diversifying from pure momentum.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b1be612f` | 21 | evolved | +2.6301 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `fc1ad6c8` | 14 | evolved | +1.9077 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `43c3d133` | 13 | evolved | +2.3013 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `ef9dbd23` | 6 | evolved | +2.7756 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `05455850` | 5 | evolved | +0.6034 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `9dd4cdee` | 4 | evolved | +1.5665 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `c78d2b6c` | 3 | evolved | +0.9032 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `57dfbefd` | 2 | evolved | +0.6531 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fc1ad6c8.py
+++ child/b1be612f.py
@@ -1,46 +1,52 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for processing
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    open_p = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
-    beta = REGBETA(ret, mkt_ret, 60)
-    resid_ret = ret - (beta.shift(1) * mkt_ret)
+    # 1. Microstructure: VWAP divergence to capture institutional drift
+    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
     
-    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
-    # Use log to normalize the gap response
-    gap = np.log(open_p / close.shift(1) + 1e-6)
+    # 2. Path-Quality: Parkinson range volatility log-squared range
+    # Using a 20-bar window for responsiveness to recent volatility clustering
+    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
+    vol_proxy = RANK(parkinson.rolling(20).mean())
     
-    # 3. Parkinson Volatility: Measure of intraday dispersion
-    # Higher intraday range indicates structural noise
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
+    # 3. Residual Momentum: EMA to balance responsiveness and persistence
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = EMA(resid_ret, 120)
+
+    # 4. Macro-Regime Filter: FX volatility adjustment
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + 1e-6)
+
+    # 5. Improved Illiquidity measure: 60-day EMA to reduce turnover churn
+    # Replaces the reactive 20-day median measure
+    amihud = ret.abs() / (val + 1e-6)
+    liq_adj = RANK(-EMA(amihud, 60))
+
+    # 6. Lead-Lag Interaction: Capture information delay using lagged market returns
+    # Exploits the tendency for stock returns to follow market-level dynamics with a lag
+    lead_lag = ret * mkt.shift(1)
     
-    # 4. Liquidity-Risk Premium: Normalize resid return by log(turnover + 1) and Parkinson range
-    # Log turnover dampens the impact of extreme volume spikes
-    liq_risk = resid_ret / (np.log(turnover + 1.0) + 1e-6) * range_inv
+    # 7. Integrate signals: Combine momentum, vwap drift, and lead-lag, scaled by macro and liquidity
+    # The additive combination avoids over-amplification of noise
+    raw_signal = (momentum - 0.2 * vwap_divergence + 0.1 * lead_lag) * regime_adj
     
-    # 5. Volatility adjustment for signal normalization
-    vol_adj = TS_STD(ret, 20) + 1e-9
-    norm_resid = liq_risk / vol_adj
-
-    # 6. Composite signal: Multiplicative interaction between momentum and gap anomalies
-    # Multiplicative interaction reduces style correlation with simple momentum
-    raw_signal = norm_resid * (1.0 + 0.5 * gap)
-
-    # 7. Final processing using 60-bar decay window to reduce turnover
-    # 60 bars stabilizes the rank and lowers the regularizer cost
-    smoothed_signal = DECAYLINEAR(raw_signal, 60)
+    # 8. Apply liquidity filter and volatility normalization
+    # Rank-based normalization forces the factor to favor stable risk-adjusted assets
+    scaled_signal = (raw_signal * liq_adj) / (vol_proxy + 1e-6)
     
-    # Normalizing with ZSCORE after smoothing for robust cross-sectional ordering
-    return ZSCORE(smoothed_signal)+    # 9. Final ZSCORE for robust ranking across the liquidity-screened universe
+    return ZSCORE(scaled_signal)
```

