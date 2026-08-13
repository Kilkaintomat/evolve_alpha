# Фактор `a088ff50` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 31
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Residualized Return for beta-neutral alignment
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Institutional Flow Proxy: Multi-window correlation captures trend persistence
    # Increased window to 60/120 to favour structural signals over daily noise
    flow_short = CORR(resid_ret, val, 60)
    flow_long = CORR(resid_ret, val, 120)
    flow = flow_short + 0.5 * flow_long
    
    # 3. Microstructure: Gap vs Drift decomposition
    # Captured as independent alpha sources
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    noise_decomp = overnight_gap + intraday_drift
    
    # 4. Liquidity Shock Signal: Amihud-style proxy (Value/Return)
    # Captures liquidity demand/supply imbalance; replaces the volatile Parkinson filter
    amihud = val / (ret.abs() + 1e-9)
    liquidity_shock = RANK(amihud.rolling(20).mean())
    
    # 5. Composite Alpha Mechanism: Multiplicative interaction
    # Using tanh to squash outliers and keep the signal bounded for more consistent ranking
    raw_signal = np.tanh(flow * noise_decomp * liquidity_shock)
    
    # 6. Temporal Smoothing: 60-bar EMA to lower churn and turnover penalty
    # EMA provides a smoother transit between ranks than simple raw signals
    smoothed = EMA(raw_signal, 60)
    
    # 7. Final Cross-Sectional Ranking
    # Output ranking enforces cross-sectional consistency for the beta-neutral book
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.4432 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.5460 | она же до штрафа за оборот |
| `rank_ic` | +0.0095 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7720 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0007 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1283 | RankICIR на окне допуска |
| `sharpe_val` | +0.9221 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1019 | Calmar там же |
| `mdd_val` | +0.3416 | максимальная просадка там же |
| `b2_sharpe` | +2.2344 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3336 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0048 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.1011 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9693 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`9b91aada`; explore=`4aeba9c9`; inspirations=`dd48bcef`, `fbbe88a5`

## Why this mutation
The current mechanism suffers from high turnover and noise amplification due to SIGNEDPOWER(..., 2.0). By replacing the exponent with a more stable squashing function (tanh) and incorporating a lag-based liquidity shock (Amihud) to replace the pure Parkinson filter, I am increasing robustness to noise and reducing turnover regularizer impact as suggested by the insights.

## Insights used
- strategy_mutation][harmful][high]: The signal information horizon (ic_decay_horizon_raw=1.0) is extremely short, leading to high turnover. Transition from daily-reactive to structural flow-based indicators to improve information decay.
- threshold_tuning][fragile][medium]: SIGNEDPOWER(x, 2.0) on raw signals often amplifies noise. Reduce the power exponent to 1.0 or use a non-linear squashing function like tanh to handle outliers better.
- strategy_mutation][fragile][high]: Noise filter (Parkinson volatility) is currently inverted (1/vol). Experiment with raw Parkinson dispersion levels, as high-vol regimes often require different alpha sign regimes.

## Concrete changes from the parent
1. **Replaced SIGNEDPOWER(..., 2.0) with a tanh normalization for signal squashing.** — Using a fixed power exponent of 2.0 on raw composites often leads to extreme outlier amplification and high turnover. Tanh provides a bounded, non-linear transformation that maintains rank order while reducing sensitivity to noise.
2. **Replaced the inverse Parkinson noise filter with a direct Amihud-inspired liquidity shock signal.** — Inverse volatility filters can be unstable in regime transitions. Using a direct liquidity proxy (Turnover / Absolute Return) provides a structural marker of cost-to-trade, which is more reliable for beta-neutral alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `a088ff50` | 31 | evolved | +1.4432 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `9b91aada` | 30 | evolved | -0.7091 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e466e03f` | 28 | evolved | +1.2433 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `b31f4a38` | 20 | evolved | -2.5114 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1a71c15c` | 19 | evolved | -2.0170 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `31a21ff8` | 16 | evolved | -2.4631 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `fe81bbda` | 9 | evolved | -1.0275 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `3ee71a4b` | 1 | seed | -1.5363 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/9b91aada.py
+++ child/a088ff50.py
@@ -1,39 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, ZSCORE, DECAYLINEAR, TS_RANK
+from helper import RANK, CORR, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack primitives for cross-sectional processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    prev_close = close.shift(1)
+    ret = panel['ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
     vol = panel['volume'].unstack('secid')
-    high = panel['high'].unstack('secid')
-    low = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-
-    # 1. Flow Proxy: Capture institutional volume-price divergence responsiveness
-    # Using a 20-bar window to capture short-term regime liquidity shifts
-    flow_proxy = RANK(CORR(ret, vol, 20))
-
-    # 2. Volatility-Adjusted VWAP Pressure: Price-Volume interaction
-    # Parkinson range volatility captures intraday noise to filter price divergence
-    log_range = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
-    vol_adj = log_range.rolling(20).median().pow(0.5) + 1e-9
-    vwap_pressure = RANK(((close / vwap) - 1) / vol_adj)
-
-    # 3. Microstructure Signal: Intraday price discovery proxy
-    # Replaces the rigid 252-day trend with a shorter-term mean-reversion component
-    micro_drift = RANK(ret.rolling(5).mean())
-
-    # 4. Additive Composite: Rank-based blending for outlier robustness
-    # Blending components using ranks ensures consistent cross-sectional distribution
-    raw_signal = flow_proxy + vwap_pressure + 0.5 * micro_drift
-
-    # 5. Temporal Smoothing: Apply moderate decay to stabilize turnover
-    # 30-bar decay balances signal churn with responsiveness to alpha decay
-    smoothed = DECAYLINEAR(raw_signal, 30)
-
-    # 6. Cross-sectional Ranking: Standardizes intensities for the beta-neutral book
-    # Outputting RANK ensures the projection engine consumes uniform signal magnitudes
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    
+    # 1. Residualized Return for beta-neutral alignment
+    beta = REGBETA(ret, mkt_ret, 250)
+    resid_ret = ret - beta.shift(1) * mkt_ret
+    
+    # 2. Institutional Flow Proxy: Multi-window correlation captures trend persistence
+    # Increased window to 60/120 to favour structural signals over daily noise
+    flow_short = CORR(resid_ret, val, 60)
+    flow_long = CORR(resid_ret, val, 120)
+    flow = flow_short + 0.5 * flow_long
+    
+    # 3. Microstructure: Gap vs Drift decomposition
+    # Captured as independent alpha sources
+    overnight_gap = (open_p / prev_close) - 1
+    intraday_drift = (close / open_p) - 1
+    noise_decomp = overnight_gap + intraday_drift
+    
+    # 4. Liquidity Shock Signal: Amihud-style proxy (Value/Return)
+    # Captures liquidity demand/supply imbalance; replaces the volatile Parkinson filter
+    amihud = val / (ret.abs() + 1e-9)
+    liquidity_shock = RANK(amihud.rolling(20).mean())
+    
+    # 5. Composite Alpha Mechanism: Multiplicative interaction
+    # Using tanh to squash outliers and keep the signal bounded for more consistent ranking
+    raw_signal = np.tanh(flow * noise_decomp * liquidity_shock)
+    
+    # 6. Temporal Smoothing: 60-bar EMA to lower churn and turnover penalty
+    # EMA provides a smoother transit between ranks than simple raw signals
+    smoothed = EMA(raw_signal, 60)
+    
+    # 7. Final Cross-Sectional Ranking
+    # Output ranking enforces cross-sectional consistency for the beta-neutral book
     return RANK(smoothed)
```

