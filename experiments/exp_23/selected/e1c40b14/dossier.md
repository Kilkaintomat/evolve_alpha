# Фактор `e1c40b14` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 29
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
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread estimator (2-day high/low ratio)
    # Captures bid-ask spread proxies; higher spread indicates lower liquidity
    hl_ratio = np.log(high / (low + 1e-6))
    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))

    # 2. VWAP divergence: Relative price positioning for institutional flow
    adv = val.rolling(60).median()
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
    
    # 3. Overnight Gap: Information diffusion between market sessions
    gap = (open_p / close.shift(1)) - 1.0
    
    # 4. Residual Momentum: Long-term trend capture with high persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 250)

    # 5. Macro-Regime Filter: FX volatility scaling with non-linear tanh dampening
    # Tanh bounds the regime multiplier, reducing sensitivity to extreme FX shocks
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))

    # 6. Composite Signal construction
    # Integrate momentum with microstructure friction and gap alpha
    raw_signal = (momentum + 0.1 * gap - 0.15 * vwap_divergence - 0.1 * spread) * regime_adj
    
    # 7. Final ranking with heavy smoothing for turnover reduction
    # EMA smoothing over 10 bars significantly reduces signal churn
    smoothed_signal = EMA(raw_signal, 10)
    
    # Cross-sectional normalization for ranking stability
    return ZSCORE(smoothed_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.7846 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.8921 | она же до штрафа за оборот |
| `rank_ic` | +0.0331 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.3329 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2347 | RankICIR на окне допуска |
| `sharpe_val` | +0.7561 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0444 | Calmar там же |
| `mdd_val` | +0.2966 | максимальная просадка там же |
| `b2_sharpe` | +1.1130 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1934 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0844 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +43.0148 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9576 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9759 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`94dd0eae`; explore=`7c11e029`; inspirations=`ff58441d`, `21ad211f`

## Why this mutation
I am adopting a hybrid approach to address high signal churn and improve RankIC. By incorporating a Corwin-Schultz spread estimator for liquidity and refining the volatility regime gate with a non-linear normalization, I expect to improve both signal persistence (reducing turnover_reg) and stability during volatile regimes (improving ICIR).

## Insights used
- [turnover_optimization]
- [new_mechanism]
- [bias_introduction]

## Concrete changes from the parent
1. **Introduced Corwin-Schultz spread estimator as a microstructure liquidity proxy.** — This captures stock-specific liquidity friction which is more robust than simple volume-based turnover, helping differentiate between genuine trends and noise.
2. **Refined the volatility regime gate using a non-linear tanh scaling.** — Replacing static linear scaling with a sigmoid-like transformation prevents extreme output values in high-volatility regimes, mitigating the impact of outlier volatility spikes on the final rank.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e1c40b14` | 29 | evolved | +2.7846 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `94dd0eae` | 22 | evolved | +2.0924 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `c962b132` | 4 | evolved | +1.1536 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e7439d5d` | 2 | evolved | +2.1258 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `e0684924` | 1 | seed | +1.1160 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/94dd0eae.py
+++ child/e1c40b14.py
@@ -7,45 +7,43 @@
     # Unstack base data for cross-sectional processing
     close = panel['close'].unstack('secid')
     open_p = panel['open'].unstack('secid')
-    prev_close = close.shift(1)
     vwap = panel['vwap'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
     val = panel['value'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
 
-    # 1. Overnight vs Intraday Alpha Decomposition
-    # Captures risk factor differentials between overnight gaps and intraday action
-    overnight_ret = (open_p / (prev_close + 1e-9)) - 1.0
-    intraday_ret = (close / (open_p + 1e-9)) - 1.0
-    gap_alpha = overnight_ret - intraday_ret
+    # 1. Microstructure: Corwin-Schultz spread estimator (2-day high/low ratio)
+    # Captures bid-ask spread proxies; higher spread indicates lower liquidity
+    hl_ratio = np.log(high / (low + 1e-6))
+    spread = np.sqrt(hl_ratio * hl_ratio.shift(1))
 
-    # 2. Institutional pressure: VWAP imbalance smoothed to reduce churn
-    price_imbalance = (close / (vwap + 1e-9) - 1.0) * RANK(val)
+    # 2. VWAP divergence: Relative price positioning for institutional flow
+    adv = val.rolling(60).median()
+    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * (val / (adv + 1e-6))
     
-    # 3. Adaptive Parkinson range for dynamic volatility capture
-    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2)
-    vol_proxy = DECAYLINEAR(parkinson, 60)
+    # 3. Overnight Gap: Information diffusion between market sessions
+    gap = (open_p / close.shift(1)) - 1.0
     
-    # 4. Residual Momentum with 360-day decay to capture long-term structural trends
+    # 4. Residual Momentum: Long-term trend capture with high persistence
     beta = REGBETA(ret, mkt, 60)
     resid_ret = ret - (beta.shift(1) * mkt)
-    momentum = DECAYLINEAR(resid_ret, 360)
+    momentum = DECAYLINEAR(resid_ret, 250)
+
+    # 5. Macro-Regime Filter: FX volatility scaling with non-linear tanh dampening
+    # Tanh bounds the regime multiplier, reducing sensitivity to extreme FX shocks
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    regime_adj = np.tanh(1.0 / (fx_vol + 1e-3))
+
+    # 6. Composite Signal construction
+    # Integrate momentum with microstructure friction and gap alpha
+    raw_signal = (momentum + 0.1 * gap - 0.15 * vwap_divergence - 0.1 * spread) * regime_adj
     
-    # 5. Amihud Shock: Microstructure liquidity friction
-    amihud = (ret.abs() / (val + 1e-9))
-    amihud_shock = RANK(amihud / amihud.rolling(60).mean())
+    # 7. Final ranking with heavy smoothing for turnover reduction
+    # EMA smoothing over 10 bars significantly reduces signal churn
+    smoothed_signal = EMA(raw_signal, 10)
     
-    # 6. Combined signal with gap addition and reduced liquidity drag
-    # Using gap_alpha as a new alpha component to differentiate from pure momentum
-    raw_signal = (momentum - 0.2 * price_imbalance + 0.3 * gap_alpha) / (amihud_shock + 0.5)
-    
-    # 7. Final scaled signal with EMA smoothing to lower turnover and stabilize rank
-    # Smoothing addresses high churn identified in lineage metrics
-    smoothed_signal = EMA(raw_signal, 5)
-    regime_gate = 1.0 / (1.0 + RANK(vol_proxy))
-    scaled_signal = smoothed_signal * regime_gate
-    
-    # 8. Final cross-sectional normalization
-    return ZSCORE(scaled_signal)+    # Cross-sectional normalization for ranking stability
+    return ZSCORE(smoothed_signal)
```

