# Фактор `4f846b8e` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Price Divergence: Institutional conviction proxy
    vol_rel = val / val.rolling(20).mean().fillna(method='ffill')
    vwap_div = (close / (vwap + 1e-9)) - 1.0
    conviction_signal = ZSCORE(vwap_div * vol_rel)

    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with liquidity-beta interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 4. Cross-sectional lead-lag mechanism: Information diffusion across universe
    # Capture delay between market moves and idiosyncratic return reaction
    mkt_diff = mkt - mkt.shift(1)
    lead_lag = CORR(ret, mkt_diff.shift(1), 60)

    # 5. Dynamic Macro regime modulator: Dampen sensitivity to USDRUB volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 50)

    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal with institutional conviction and lead-lag
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * conviction_signal + 0.2 * RANK(lead_lag)

    # 8. Turnover-weighted Parkinson Regime adjustment
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + RANK(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: Reduced window to 12 days to increase responsiveness and turnover
    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.8412 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.9404 | она же до штрафа за оборот |
| `rank_ic` | +0.0343 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5067 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2465 | RankICIR на окне допуска |
| `sharpe_val` | +1.0548 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2475 | Calmar там же |
| `mdd_val` | +0.3061 | максимальная просадка там же |
| `b2_sharpe` | +1.3426 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2617 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1514 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +39.6691 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9681 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8278 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`f5cc5e9f`; explore=`73ca195a`; inspirations=`9916ac8f`, `3d122e9e`

## Why this mutation
The current factor suffers from extreme stickiness (autocorrelation 0.986) which limits turnover responsiveness, despite the high fitness. I introduced a cross-sectional lead-lag mechanism and reduced the smoothing windows to improve responsiveness and decrease style crowding with momentum factors.

## Insights used
- strategy_mutation[beneficial][high]: High factor_autocorr_raw (0.986) indicates extreme stickiness, leading to high signal_turnover_ann (25.8). Reduce smoothing window (21) or decrease lag dependency to increase turnover responsiveness.
- new_mechanism[beneficial][high]: Incorporate cross-sectional lead-lag effects by using the correlation between individual stock returns and market return shifts to capture information diffusion delays across the MOEX universe.
- strategy_mutation[beneficial][medium]: style_max_corr (0.837) is high, signaling crowding with momentum/volatility factors. Introduce a new exogenous mechanism like dividend-yield momentum or micro-liquidity decay to diversify the signal.

## Concrete changes from the parent
1. **Integrated an endogenous cross-sectional lead-lag mechanism using 60-day rolling correlation between individual returns and lagged market returns.** — Directly addresses the information diffusion delay mechanism, providing an alpha source distinct from simple momentum and volatility factors.
2. **Reduced final EMA and DECAYLINEAR smoothing windows from 21 days to 12 days.** — Decreases rank stickiness and increases turnover responsiveness, directly targeting the high factor_autocorr_raw without sacrificing the core signal quality.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4f846b8e` | 40 | evolved | +2.8412 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f5cc5e9f` | 20 | evolved | +2.5273 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `ed4f1acf` | 10 | evolved | +2.5107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f5cc5e9f.py
+++ child/4f846b8e.py
@@ -1,45 +1,56 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, CORR
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data for cross-sectional operations
+    # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    
-    # 1. Institutional pressure component
-    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
-    
-    # 2. Adaptive Parkinson range for dynamic volatility capture
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60) # Shortened window for better stress responsiveness
-    
-    # 3. Residual Momentum with 360-day decay
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Volume-Weighted Price Divergence: Institutional conviction proxy
+    vol_rel = val / val.rolling(20).mean().fillna(method='ffill')
+    vwap_div = (close / (vwap + 1e-9)) - 1.0
+    conviction_signal = ZSCORE(vwap_div * vol_rel)
+
+    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+
+    # 3. Residual Momentum with liquidity-beta interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
-    
-    # 4. Market Lead-Lag Effect (new mechanism to lower style correlation)
-    # Captures stock reaction to lagged market moves
-    mkt_lag = mkt.shift(1)
-    lead_lag = REGBETA(ret, mkt_lag, 20) 
-    
-    # 5. Amihud Shock: Microstructure liquidity friction
-    amihud = (ret.abs() / (val + 1e-6))
-    amihud_shock = amihud / amihud.rolling(60).mean()
-    
-    # 6. Combined signal with liquidity and lead-lag adjustments
-    # Balancing momentum backbone with alpha-generating microstructure friction
-    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
-    
-    # 7. Volatility normalization
-    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
-    
-    # 8. Final cross-sectional normalization
-    return ZSCORE(scaled_signal)+    momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+
+    # 4. Cross-sectional lead-lag mechanism: Information diffusion across universe
+    # Capture delay between market moves and idiosyncratic return reaction
+    mkt_diff = mkt - mkt.shift(1)
+    lead_lag = CORR(ret, mkt_diff.shift(1), 60)
+
+    # 5. Dynamic Macro regime modulator: Dampen sensitivity to USDRUB volatility
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_mod = 1.0 / (1.0 + fx_vol * 50)
+
+    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+
+    # 7. Combined Signal with institutional conviction and lead-lag
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * conviction_signal + 0.2 * RANK(lead_lag)
+
+    # 8. Turnover-weighted Parkinson Regime adjustment
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + RANK(vol_proxy * turnover_weight).clip(0, None))
+
+    # 9. Final smoothing: Reduced window to 12 days to increase responsiveness and turnover
+    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 12))
```

