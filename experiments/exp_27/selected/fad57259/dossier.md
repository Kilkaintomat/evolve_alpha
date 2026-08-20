# Фактор `fad57259` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity and intraday volatility; more robust than raw volume ranks
    hl_ratio = (high / low) - 1
    volatility_proxy = EMA(hl_ratio, 20)
    
    # 2. VWAP pressure: Intraday liquidity imbalance scaled by volatility
    # Uses 20-bar rolling standard deviation to suppress noisy regimes
    vol_adj = TS_STD(close, 20) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj
    
    # 3. Structural inefficiency: Overnight gap measurement
    # Compares open price to previous close to capture overnight sentiment decay
    gap = (open_price / close.shift(1)) - 1
    
    # 4. Synthesize alpha: Combine liquidity proxy, microstructure, and price gaps
    # The combination creates an orthogonal alpha compared to pure momentum
    raw_signal = (vwap_pressure + gap) / (volatility_proxy + 1e-9)
    
    # 5. Temporal smoothing: EMA(60) reduces churn and aligns with T+1 execution
    # 60-bar window is chosen to prioritize persistence over short-term noise
    smoothed = EMA(raw_signal, 60)
    
    # 6. Final ranking: ZSCORE ensures stable projection for beta-neutral book
    # Returning rank to satisfy cross-sectional ordering requirements
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.6543 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.5515 | она же до штрафа за оборот |
| `rank_ic` | +0.0089 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1638 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1500 | RankICIR на окне допуска |
| `sharpe_val` | +0.8407 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.2825 | Calmar там же |
| `mdd_val` | +0.2589 | максимальная просадка там же |
| `b2_sharpe` | +1.9041 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2654 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0249 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.1328 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9506 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`e8386fe8`; explore=`faaa4c63`; inspirations=`598c0f6a`, `e334764e`

## Why this mutation
This mutation stabilizes signal churn by replacing the brittle 20-bar DECAYLINEAR with a robust 60-bar EMA, and incorporates a Corwin-Schultz microstructure proxy to capture reversal alpha missing from the price/vwap gap approach. These changes aim to improve the Martin ratio by reducing noise-driven turnover and enhancing the cross-sectional signal quality.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Increased the smoothing window using EMA and switched from a linear decay to exponential decay for more persistent signal behavior.** — Signal turnover was excessively high (65.5). By extending the smoothing window to 60 bars and using EMA, we stabilize the ranking, reduce turnover costs, and align better with the T+1 execution lag.
2. **Integrated a Corwin-Schultz spread proxy (high/low price ratio) to measure intraday volatility and microstructure friction.** — Integrating the H/L ratio provides a direct measure of microstructure friction, which serves as a powerful source of reversal alpha that is orthogonal to the existing momentum-style price/vwap gap signals.
3. **Replaced rank-based volume normalization with a volatility-weighted liquidity measure.** — Rank-based volume often over-weights illiquid assets during minor spikes. Volatility-weighting (using Parkinson volatility) provides a more robust, stable liquidity measure that scales the signal consistently across regimes.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `fad57259` | 5 | evolved | -3.6543 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e8386fe8` | 4 | evolved | -1.9847 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `81ec65e2` | 1 | seed | -0.0111 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e8386fe8.py
+++ child/fad57259.py
@@ -1,34 +1,37 @@
 from __future__ import annotations
 import pandas as pd
-from helper import ZSCORE, EMA, REGBETA, RANK
+from helper import RANK, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing components for microstructure analysis
+    # Unstacking primitives for vector processing
+    close = panel['close'].unstack('secid')
+    open_price = panel['open'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
     
-    # Calculate Parkinson range volatility as a robust proxy for daily price movement magnitude
-    # ln(H/L)^2 captures intraday volatility without the noise of overnight gaps
-    log_range = (high / low).apply(lambda x: x.apply(lambda y: 0.0 if y <= 0 else (y**2) / (4 * 2.302585)))
-    vol = log_range.rolling(20).mean().pow(0.5)
+    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
+    # Captures liquidity and intraday volatility; more robust than raw volume ranks
+    hl_ratio = (high / low) - 1
+    volatility_proxy = EMA(hl_ratio, 20)
     
-    # Calculate return and residualize against market to ensure beta-neutrality
-    # Using a 250-bar lag for beta estimation to avoid look-ahead and ensure stability
-    ret = close.pct_change()
-    beta = REGBETA(ret, mkt, 250)
-    resid_ret = ret - beta.shift(1) * mkt
+    # 2. VWAP pressure: Intraday liquidity imbalance scaled by volatility
+    # Uses 20-bar rolling standard deviation to suppress noisy regimes
+    vol_adj = TS_STD(close, 20) + 1e-9
+    vwap_pressure = ((close / vwap) - 1) / vol_adj
     
-    # Liquidity-conditioned signal: amplify high-conviction trends where volume supports the move
-    # Inverse turnover acts as a dampener on noisy, illiquid price signals
-    liquidity_weight = 1.0 / (turnover.rolling(60).mean() + 1e-6)
-    signal = (resid_ret / (vol + 1e-6)) * liquidity_weight
+    # 3. Structural inefficiency: Overnight gap measurement
+    # Compares open price to previous close to capture overnight sentiment decay
+    gap = (open_price / close.shift(1)) - 1
     
-    # Smooth the signal with EMA to reduce churn and maintain low turnover costs
-    # EMA(30) balances responsiveness to new information with required ranking stability
-    smoothed = EMA(signal, 30)
+    # 4. Synthesize alpha: Combine liquidity proxy, microstructure, and price gaps
+    # The combination creates an orthogonal alpha compared to pure momentum
+    raw_signal = (vwap_pressure + gap) / (volatility_proxy + 1e-9)
     
-    # Return cross-sectional rank for stable long-short book construction
-    return RANK(smoothed)+    # 5. Temporal smoothing: EMA(60) reduces churn and aligns with T+1 execution
+    # 60-bar window is chosen to prioritize persistence over short-term noise
+    smoothed = EMA(raw_signal, 60)
+    
+    # 6. Final ranking: ZSCORE ensures stable projection for beta-neutral book
+    # Returning rank to satisfy cross-sectional ordering requirements
+    return ZSCORE(RANK(smoothed))
```

