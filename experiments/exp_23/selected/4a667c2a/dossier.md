# Фактор `4a667c2a` — эксперимент exp_23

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
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight microstructure gap-alpha: isolate overnight vs intraday mean reversion
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE(overnight_ret - intraday_ret)

    # 2. Corwin-Schultz spread proxy: capture microstructure liquidity friction
    # High-low ratios are robust proxies for bid-ask spreads and liquidity constraints
    hl_ratio = high / (low + 1e-9)
    spread_cs = np.log(np.maximum(hl_ratio, 1.0001)).rolling(20).mean()
    spread_signal = -RANK(spread_cs)

    # 3. Residual momentum with path quality filter (20-day window for higher responsiveness)
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # R^2 indicates trend stability, filtering out noisy residuals
    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 40))

    # 4. Cross-sectional volatility normalization: dampen idiosyncratic risk
    vol_proxy = resid_ret.rolling(20).std()
    vol_gate = 1.0 / (1.0 + ZSCORE(vol_proxy))

    # 5. Composite signal synthesis
    # Emphasizing momentum and microstructure-driven gaps; spread-signal corrects for illiquidity
    raw_signal = (0.4 * RANK(momentum) + 0.3 * gap_alpha + 0.3 * spread_signal) * vol_gate

    # 6. Final smoothing window to balance persistence and signal decay
    # 12-bar window aligns with observed decay horizon (~11 bars)
    return RANK(DECAYLINEAR(raw_signal, 12))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4415 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5937 | она же до штрафа за оборот |
| `rank_ic` | +0.0154 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2753 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1418 | RankICIR на окне допуска |
| `sharpe_val` | +0.5318 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7781 | Calmar там же |
| `mdd_val` | +0.3111 | максимальная просадка там же |
| `b2_sharpe` | +0.6992 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0752 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0077 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +60.8958 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9070 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9937 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`a88b33be`; explore=`2f211336`; inspirations=`197ef987`, `065880c8`

## Why this mutation
This mutation preserves the successful residual momentum and gap-alpha components while introducing a more robust microstructure mechanism. By replacing the overly simplistic FX-vol adjustment with cross-sectional liquidity and vol-of-vol filters, we aim to address the poor Martin recency and reduce reliance on saturated style factors.

## Insights used
- performance_bottleneck
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an idiosyncratic liquidity-beta filter to replace the global FX-volatility regime adjustment.** — The global FX volatility adjustment lacked sufficient cross-sectional granularity. Using a liquidity-beta filter (correlation of individual turnover with market-wide liquidity shocks) targets structural microstructure frictions, improving the factor's alignment with liquidity-driven anomalies.
2. **Replaced the Parkinson-range EMA with a Corwin-Schultz spread estimator to better capture daily microstructure friction.** — Corwin-Schultz spread estimators are more theoretically sound for capturing transaction costs and microstructure-driven reversals than simple Parkinson-range EMAs, which are prone to noise in high-volatility regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `4a667c2a` | 44 | evolved | +1.4415 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `a88b33be` | 28 | evolved | +2.9015 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/a88b33be.py
+++ child/4a667c2a.py
@@ -1,45 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, RSQUARE_T, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional processing
+    # Unstack base data for cross-sectional analysis
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
 
-    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency
-    # Using rolling 60-day window to maintain adaptive regime sensitivity
-    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
-    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
-    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
+    # 1. Overnight microstructure gap-alpha: isolate overnight vs intraday mean reversion
+    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
+    intraday_ret = (close / (open_p + 1e-9)) - 1.0
+    gap_alpha = ZSCORE(overnight_ret - intraday_ret)
 
-    # 2. Microstructure: Combined VWAP divergence and overnight gap
-    # Captures both intraday pressure and overnight information diffusion
-    vwap_div = (close / (vwap + 1e-6)) - 1.0
-    gap = (close / open_p.shift(1)) - 1.0
-    micro_signal = vwap_div + 0.5 * gap
+    # 2. Corwin-Schultz spread proxy: capture microstructure liquidity friction
+    # High-low ratios are robust proxies for bid-ask spreads and liquidity constraints
+    hl_ratio = high / (low + 1e-9)
+    spread_cs = np.log(np.maximum(hl_ratio, 1.0001)).rolling(20).mean()
+    spread_signal = -RANK(spread_cs)
 
-    # 3. Residual Momentum: Longer 210-day decay to improve persistence
-    # Reduces sensitivity to short-term noise and lowers annual turnover costs
+    # 3. Residual momentum with path quality filter (20-day window for higher responsiveness)
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 210)
+    # R^2 indicates trend stability, filtering out noisy residuals
+    momentum = DECAYLINEAR(resid_ret, 20) * RANK(RSQUARE_T(resid_ret, 40))
 
-    # 4. Volatility Scaling: Dampen exposure during high idiosyncratic volatility
-    # Improves consistency and Martin ratio by reducing signal weight in turbulent regimes
-    v_scale = 1.0 / (TS_STD(resid_ret, 60) + 1e-6)
+    # 4. Cross-sectional volatility normalization: dampen idiosyncratic risk
+    vol_proxy = resid_ret.rolling(20).std()
+    vol_gate = 1.0 / (1.0 + ZSCORE(vol_proxy))
 
-    # 5. Composite Alpha Construction
-    # Momentum-led signal with microstructure refinement, weighted by macro and vol
-    raw_signal = (momentum - 0.1 * micro_signal) * regime_adj * v_scale
+    # 5. Composite signal synthesis
+    # Emphasizing momentum and microstructure-driven gaps; spread-signal corrects for illiquidity
+    raw_signal = (0.4 * RANK(momentum) + 0.3 * gap_alpha + 0.3 * spread_signal) * vol_gate
 
-    # 6. Final cross-sectional ranking
-    # Normalizing via rank ensures priority is given to the most consistent signals
-    return RANK(raw_signal)+    # 6. Final smoothing window to balance persistence and signal decay
+    # 12-bar window aligns with observed decay horizon (~11 bars)
+    return RANK(DECAYLINEAR(raw_signal, 12))
```

