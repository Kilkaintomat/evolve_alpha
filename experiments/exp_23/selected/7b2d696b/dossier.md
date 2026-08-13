# Фактор `7b2d696b` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 45
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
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
    # Capture information diffusion lag
    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))

    # 3. Microstructure and New Abnormal Turnover Mechanism
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
    # Abnormal Turnover to capture institutional persistence
    abnormal_turnover = RANK(val / TS_MEAN(val, 252))

    # 4. Consolidated Regime Modulator
    # FX volatility and market stress proxy combined to form a single gate
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_gate = 1.0 / (1.0 + fx_vol * 20 + DECAYLINEAR(parkinson, 60))

    # 5. Combined Signal with momentum, microstructure, and institutional flow
    # Integrating abnormal turnover increases the alpha horizon
    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover

    # 6. Final adaptive smoothing using 10-bar EMA to improve recency sensitivity
    return RANK(EMA(raw_signal * vol_gate, 10))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4654 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5965 | она же до штрафа за оборот |
| `rank_ic` | +0.0418 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.4395 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2421 | RankICIR на окне допуска |
| `sharpe_val` | +0.7392 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.9932 | Calmar там же |
| `mdd_val` | +0.3004 | максимальная просадка там же |
| `b2_sharpe` | +0.5970 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1013 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0744 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +52.4463 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9576 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
**Mutation archetype:** Hybrid

**Parents:** exploit=`73ca195a`; explore=`9916ac8f`; inspirations=`9115298b`, `4a667c2a`

## Why this mutation
I introduced an abnormal turnover mechanism to capture institutional flow persistence and simplified the regime-neutrality layer to reduce redundancy. These changes aim to lower signal turnover and improve the stability of the signal by filtering out noise from short-term liquidity gates.

## Insights used
- Introduce a new 'Abnormal Turnover' component: rank(val / ts_mean(val, 252)) to capture institutional flow persistence, distinct from the short-term 20-day liquidity gates currently used.
- Current signal combines multiple gates (liq_gate, regime_gate, regime_mod). The redundancy likely dilutes the signal. Simplify to a single, robust regime-neutrality layer to reduce style correlation (0.698).

## Concrete changes from the parent
1. **Introduced an Abnormal Turnover signal using 252-day relative volume.** — Abnormal turnover often reflects persistent institutional activity rather than market-wide noise, providing a more stable and less style-correlated signal than short-term liquidity gates.
2. **Consolidated regime-neutrality logic into a single multiplicative modulator.** — Replacing multiple overlapping gates (liq_gate, regime_mod, regime_gate) with one combined regime modulator reduces signal redundancy and decreases style correlation, improving overall factor robustness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7b2d696b` | 45 | evolved | +3.4654 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `73ca195a` | 39 | evolved | +3.1343 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `b7dfa499` | 22 | evolved | +2.4707 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `9dde0518` | 21 | evolved | +2.6644 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/73ca195a.py
+++ child/7b2d696b.py
@@ -1,55 +1,48 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MAX
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base data
     close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
     usdrub = panel['usdrub'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
 
-    # 1. Volume-Weighted Price Divergence: Institutional conviction signal
-    # Replaces the higher-turnover gap_alpha component with a more stable trend proxy
-    vol_rel = val / val.rolling(20).mean().fillna(method='ffill')
-    vwap_div = (close / (vwap + 1e-9)) - 1.0
-    conviction_signal = ZSCORE(vwap_div * vol_rel)
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    rel_ovn_vol = vol.div(vol.rolling(20).mean())
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Corwin-Schultz spread proxy for microstructure cost estimation
-    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
-
-    # 3. Residual Momentum with liquidity-beta interaction
+    # 2. Residual Momentum with Lead-Lag interaction
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
     momentum = DECAYLINEAR(resid_ret, 60)
-    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
-    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
+    # Capture information diffusion lag
+    lagged_mkt_beta = REGBETA(resid_ret, mkt.shift(1), 60)
+    momentum = momentum * (1.0 + 0.3 * RANK(lagged_mkt_beta))
 
-    # 4. Long-term mean reversion factor
-    long_term_rev = close / TS_MAX(high, 252) - 1.0
+    # 3. Microstructure and New Abnormal Turnover Mechanism
+    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 20)
+    # Abnormal Turnover to capture institutional persistence
+    abnormal_turnover = RANK(val / TS_MEAN(val, 252))
 
-    # 5. Dynamic Macro regime modulator: Dampen factor sensitivity to USDRUB volatility
+    # 4. Consolidated Regime Modulator
+    # FX volatility and market stress proxy combined to form a single gate
     fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    regime_mod = 1.0 / (1.0 + fx_vol * 50)
+    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
+    vol_gate = 1.0 / (1.0 + fx_vol * 20 + DECAYLINEAR(parkinson, 60))
 
-    # 6. Continuous Amihud Liquidity Gate with sigmoid transform
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(10.0 * (amihud_rel - 1.0)))
+    # 5. Combined Signal with momentum, microstructure, and institutional flow
+    # Integrating abnormal turnover increases the alpha horizon
+    raw_signal = (RANK(momentum) * 0.4) - 0.2 * RANK(spread_proxy) + 0.3 * gap_alpha + 0.3 * abnormal_turnover
 
-    # 7. Combined Signal with microstructure and institutional conviction mechanics
-    raw_signal = (RANK(momentum) * liq_gate) - 0.2 * RANK(spread_proxy) + 0.3 * conviction_signal + 0.1 * RANK(long_term_rev)
-
-    # 8. Turnover-weighted Parkinson Regime adjustment: Using RANK to keep cross-sectional consistency
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
-    turnover_weight = RANK(val.rolling(20).mean())
-    regime_gate = 1.0 / (1.0 + RANK(vol_proxy * turnover_weight).clip(0, None))
-
-    # 9. Final smoothing: Increased window to 21 days for noise reduction and recency improvement
-    return RANK(DECAYLINEAR(raw_signal * regime_gate * regime_mod, 21))+    # 6. Final adaptive smoothing using 10-bar EMA to improve recency sensitivity
+    return RANK(EMA(raw_signal * vol_gate, 10))
```

