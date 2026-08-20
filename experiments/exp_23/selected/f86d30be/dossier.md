# Фактор `f86d30be` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 44
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    ovn_vol = panel['volume'].unstack('secid')
    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)

    # 2. Residual Momentum with liquidity-beta interaction to penalize crowded names
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))

    # 3. Short-term panic-buying metric: Distance to 20-day low
    panic_rev = (close / TS_MIN(low, 20)) - 1.0

    # 4. Amihud Liquidity Gate: Linear rank-based penalty to preserve signal granularity
    amihud = (ret.abs() / (val + 1e-9))
    liq_gate = 1.0 - RANK(amihud.rolling(60).mean().fillna(method='ffill'))

    # 5. Dynamic regime gate: Parametrized by trailing 252-day factor volatility
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    factor_vol = vol_proxy.rolling(252).std().fillna(method='ffill')
    regime_gate = 1.0 / (1.0 + factor_vol * 10)

    # 6. Combined Signal construction
    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(panic_rev))

    # 7. Final smoothing: Increased to 42 bars to improve persistence and match observed decay horizon
    return RANK(DECAYLINEAR(raw_signal * regime_gate, 42))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.6507 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.6925 | она же до штрафа за оборот |
| `rank_ic` | +0.0194 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7397 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2501 | RankICIR на окне допуска |
| `sharpe_val` | +0.5457 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8353 | Calmar там же |
| `mdd_val` | +0.2920 | максимальная просадка там же |
| `b2_sharpe` | +2.3703 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3598 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0805 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +16.7228 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9947 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9054 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`beb40656`; explore=`15b90b7b`; inspirations=`b0f0d55b`, `7dd1a8e7`

## Why this mutation
The current signal suffers from excessive turnover and crowding in slow-momentum regimes. By introducing a faster volatility-adjusted mean-reversion component and parameterizing the regime gates, the strategy maintains its momentum edge while improving recency sensitivity and reducing turnover.

## Insights used
- strategy_mutation
- parameter_tuning
- mechanism_design

## Concrete changes from the parent
1. **Replaced long-term mean reversion factor with a distance-to-low panic-buying metric.** — Long-term (252-day) mean reversion often crowds momentum signals. Short-term (20-day) distance-to-low captures panic behaviors which provide better diversification and recency-weighted returns.
2. **Replaced binary sigmoid liquidity gate with a linear rank-based Amihud shift.** — Binary gates discard too much information in the middle of the distribution. Rank-based scaling preserves granularity, leading to higher rank_icir.
3. **Parameterize regime gate sensitivity by trailing 252-day volatility of the factor signal.** — Fixed scalars for regime gates fail during structural regime shifts. Dynamically adjusting sensitivity to signal volatility stabilizes performance during market stress.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `f86d30be` | 44 | evolved | +1.6507 | LLM Mutation: rewrite \| MultiModelRouter |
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
+++ child/f86d30be.py
@@ -1,7 +1,7 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack base data for cross-sectional processing
@@ -12,36 +12,36 @@
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
 
-    # 1. Microstructure: Gap Alpha captures overnight vs intraday information diffusion
+    # 1. Volume-Weighted Overnight Gap: distinguish information vs liquidity noise
     overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
     intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
+    ovn_vol = panel['volume'].unstack('secid')
+    rel_ovn_vol = ovn_vol / ovn_vol.rolling(20).mean().fillna(method='ffill')
+    gap_alpha = ZSCORE((overnight_ret - intraday_ret) * rel_ovn_vol)
 
-    # 2. Flow Alpha: Abnormal volume and VWAP-divergence
-    # Captured via price-vwap imbalance times relative volume
-    rel_vol = val / val.rolling(20).mean()
-    price_imb = (close / (vwap + 1e-9) - 1.0) * rel_vol
-    flow_alpha = DECAYLINEAR(price_imb, 20)
-
-    # 3. Residual Momentum: Beta-neutralized trend intensity with 40-bar decay
+    # 2. Residual Momentum with liquidity-beta interaction to penalize crowded names
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 40)
+    momentum = DECAYLINEAR(resid_ret, 60)
+    liq_beta = REGBETA(ret, val.sum(axis=1), 60)
+    momentum = momentum * (1.0 - 0.2 * RANK(liq_beta))
 
-    # 4. Liquidity Gate: Softened sigmoid (k=4) reduces turnover compared to k=8
+    # 3. Short-term panic-buying metric: Distance to 20-day low
+    panic_rev = (close / TS_MIN(low, 20)) - 1.0
+
+    # 4. Amihud Liquidity Gate: Linear rank-based penalty to preserve signal granularity
     amihud = (ret.abs() / (val + 1e-9))
-    amihud_rel = amihud / amihud.rolling(60).mean().fillna(method='ffill')
-    liq_gate = 1.0 / (1.0 + np.exp(4.0 * (amihud_rel - 1.0)))
+    liq_gate = 1.0 - RANK(amihud.rolling(60).mean().fillna(method='ffill'))
 
-    # 5. Regime Adjustment: Smooth damping
+    # 5. Dynamic regime gate: Parametrized by trailing 252-day factor volatility
     parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 40)
-    regime_gate = 1.0 / (1.0 + np.exp(ZSCORE(vol_proxy)))
+    vol_proxy = DECAYLINEAR(parkinson, 60)
+    factor_vol = vol_proxy.rolling(252).std().fillna(method='ffill')
+    regime_gate = 1.0 / (1.0 + factor_vol * 10)
 
-    # 6. Combined Alpha Construction: Weighted momentum, microstructure and flow
-    raw_signal = (RANK(momentum) * liq_gate) + (0.5 * gap_alpha) - 0.3 * RANK(flow_alpha)
+    # 6. Combined Signal construction
+    raw_signal = (RANK(momentum) * liq_gate) + (0.3 * gap_alpha) + (0.2 * RANK(panic_rev))
 
-    # 7. Final adaptive smoothing: Increased to 20 bars to improve persistence/autocorrelation
-    return RANK(DECAYLINEAR(raw_signal * regime_gate, 20))+    # 7. Final smoothing: Increased to 42 bars to improve persistence and match observed decay horizon
+    return RANK(DECAYLINEAR(raw_signal * regime_gate, 42))
```

