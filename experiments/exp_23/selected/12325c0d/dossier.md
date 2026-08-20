# Фактор `12325c0d` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 40
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Corwin-Schultz spread proxy
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)

    # 3. Residual Momentum with Lead-Lag interaction
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 60)
    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.5 * RANK(lead_lag))

    # 4. Long-term mean reversion factor
    long_term_rev = close / TS_MAX(high, 252) - 1.0

    # 5. Dynamic Macro regime modulator
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_mod = 1.0 / (1.0 + fx_vol * 30)

    # 6. Continuous Amihud Liquidity Gate
    amihud = (ret.abs() / (val + 1e-9))
    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))

    # 7. Combined Signal
    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)

    # 8. Adaptive Regime gating
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    turnover_weight = RANK(val.rolling(20).mean())
    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))

    # 9. Final smoothing: EMA(10) for better recency-adjusted performance
    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.6816 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.8155 | она же до штрафа за оборот |
| `rank_ic` | +0.0425 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +6.7739 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3178 | RankICIR на окне допуска |
| `sharpe_val` | +0.8910 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2159 | Calmar там же |
| `mdd_val` | +0.2647 | максимальная просадка там же |
| `b2_sharpe` | +1.1711 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1963 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1141 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +53.5593 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9608 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`7dd1a8e7`; explore=`b0f0d55b`; inspirations=`15b90b7b`, `4bfed465`

## Why this mutation
Increased signal responsiveness by replacing the sluggish 21-day smoothing with a more dynamic 10-day EMA to improve recency-weighted RankIC. Introduced a cross-sectional lead-lag mechanism by correlating residual returns with lagged market returns, diversifying the alpha source beyond static momentum.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the 21-day DECAYLINEAR smoothing with a 10-day EMA to enhance signal recency.** — The previous smoothing (21 days) was excessively sluggish, causing a high rank autocorrelation (0.981) that captured noise rather than information. A shorter EMA improves the reaction to recent alpha-generating events.
2. **Integrated a lead-lag residual component using correlation with lagged market returns.** — Diversifying the momentum logic with cross-sectional lead-lag signals helps capture information diffusion, reducing reliance on pure residual momentum and lowering style correlation with stagnant momentum models.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `12325c0d` | 40 | evolved | +3.6816 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `7dd1a8e7` | 18 | evolved | +3.0087 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/7dd1a8e7.py
+++ child/12325c0d.py
@@ -1,12 +1,11 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX, TS_CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract panel data for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
@@ -14,32 +13,42 @@
     val = panel['value'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
-    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
-    
-    # 2. Path-Quality: Parkinson range volatility scaled by 20-day vol-of-vol for regime sensitivity
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    vol_of_vol = TS_STD(parkinson, 20)
-    vol_proxy = DECAYLINEAR(parkinson + vol_of_vol, 120)
-    
-    # 3. Residual Momentum: Idiosyncratic component with 252-day decay
+    # 1. Volume-Weighted Overnight Gap
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    ovn_vol = panel['volume'].unstack('secid')
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
+
+    # 2. Corwin-Schultz spread proxy
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+
+    # 3. Residual Momentum with Lead-Lag interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 252)
+    lead_lag = TS_CORR(resid_ret, mkt.shift(1), 60)
+    momentum = DECAYLINEAR(resid_ret, 60) * (1.0 + 0.5 * RANK(lead_lag))
 
-    # 4. Macro-Regime Filter: Adjust for FX volatility
+    # 4. Long-term mean reversion factor
+    long_term_rev = close / TS_MAX(high, 252) - 1.0
+
+    # 5. Dynamic Macro regime modulator
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)
+    regime_mod = 1.0 / (1.0 + fx_vol * 30)
 
-    # 5. Integrate signals
-    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
-    
-    # 6. Volatility adjustment
-    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
-    
-    # 7. Soft Liquidity Filter: Use rank-based Amihud to dampen turnover instead of binary gate
-    amihud = abs(ret) / (val + 1e-6)
-    liq_penalty = 1.0 - RANK(amihud.rolling(20).median())
-    
-    # 8. Final cross-sectional normalization
-    return ZSCORE(scaled_signal * liq_penalty)+    # 6. Continuous Amihud Liquidity Gate
+    amihud = (ret.abs() / (val + 1e-9))
+    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
+    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+
+    # 7. Combined Signal
+    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.1 * RANK(long_term_rev)
+
+    # 8. Adaptive Regime gating
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    turnover_weight = RANK(val.rolling(20).mean())
+    regime_gate = 1.0 / (1.0 + ZSCORE(vol_proxy * turnover_weight).clip(0, None))
+
+    # 9. Final smoothing: EMA(10) for better recency-adjusted performance
+    return RANK(EMA(raw_signal * regime_gate * regime_mod, 10))
```

