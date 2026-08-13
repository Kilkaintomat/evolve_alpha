# Фактор `7db99463` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 23
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD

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
    brent = panel['brent'].unstack('secid')

    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
    # Using rolling 60-day window to maintain adaptive regime sensitivity without excessive noise
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)

    # 2. Institutional Flow: VWAP divergence scaled by value turnover
    # Captures price-volume pressure indicative of institutional accumulation
    vwap_div = (close / (vwap + 1e-6)) - 1.0
    vwap_signal = vwap_div * RANK(val)

    # 3. Residual Momentum: Idiosyncratic component with long decay to ensure persistence
    # 252-day window filters out noise while keeping the signal structural
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Volatility Normalization: Parkinson range reflects intraday dispersion better than return volatility
    # Using EMA to smooth the volatility proxy and reduce signal flickering
    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = EMA(park, 60)

    # 5. Composite Alpha Construction
    # Combined signal with momentum dominance; micro-signal acts as a correction
    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 6. Final cross-sectional normalization consistent with book constraints
    # ZSCORE removes cross-sectional mean/std bias before turning into ranks
    return RANK(ZSCORE(scaled_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9476 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.2738 | она же до штрафа за оборот |
| `rank_ic` | +0.0393 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.2988 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1828 | RankICIR на окне допуска |
| `sharpe_val` | +1.1799 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6649 | Calmar там же |
| `mdd_val` | +0.2604 | максимальная просадка там же |
| `b2_sharpe` | +1.5845 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2696 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0892 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +130.4732 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7033 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8157 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`838a6b72`; explore=`8481d939`; inspirations=`9c8935ff`, `a6fd7e09`

## Why this mutation
I am shifting the mechanism from a high-turnover microstructure-fused signal to a structural regime-modulated momentum factor. By incorporating a volume-weighted institutional pressure component (VWAP pressure) alongside a long-term decay residual momentum and scaling by a more robust volatility measure, I aim to restore signal persistence and improve the Martin ratio while reducing turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated an institutional price-pressure component (VWAP-close divergence) scaled by turnover, and normalized by a long-term Parkinson range volatility measure.** — This identifies institutional accumulation/distribution patterns that persist longer than the previous high-frequency microstructure noise, helping to stabilize turnover.
2. **Replaced short-horizon momentum with long-decay (252-day) residual momentum, modulated by a dual-volatility macro regime filter (USDRUB+BRENT).** — Long-lived trends are less susceptible to daily execution costs; combining macro volatility scaling preserves capital during regime-shifting volatility spikes.
3. **Applied a cross-sectional Z-score normalization followed by final ranking to ensure consistent distribution and mitigate outlier influence.** — Standardized inputs prevent extreme signal values derived from macro-volatility scaling, ensuring more robust ranking across different market phases.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7db99463` | 23 | evolved | +2.9476 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `838a6b72` | 19 | evolved | +2.2910 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `691f2b36` | 18 | evolved | +2.9336 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `c91978df` | 15 | evolved | +2.1643 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `1bc57a7d` | 14 | evolved | +2.1310 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `896bf3b1` | 13 | evolved | +1.3046 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `3f6bbff0` | 9 | evolved | +2.4475 | LLM Mutation: rewrite \| MultiModelRouter |
| 7 | `518b9a42` | 2 | evolved | +1.3435 | LLM Mutation: rewrite \| MultiModelRouter |
| 8 | `0a29ef8a` | 1 | seed | +0.4912 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/838a6b72.py
+++ child/7db99463.py
@@ -1,50 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD
+from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base inputs for consistent cross-sectional processing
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
     usdrub = panel['usdrub'].unstack('secid')
+    brent = panel['brent'].unstack('secid')
 
-    # 1. Idiosyncratic Momentum: Capture stock-specific skill using 60-bar residual returns
-    beta = REGBETA(ret, mkt_ret, 60)
-    resid_ret = ret - (beta.shift(1) * mkt_ret)
-    
-    # 2. Overnight Alpha: Capture gap information (Open/Close vs Prev Close)
-    gap = np.log(open_p / close.shift(1) + 1e-6)
-    
-    # 3. Microstructure Friction: Corwin-Schultz spread proxy (2-day high/low ratio)
-    # Captures bid-ask spread information more accurately than simple volume
-    hl_ratio = (np.log(high / low + 1e-6))**2
-    cs_spread = (hl_ratio + hl_ratio.shift(1)) / 2.0
-    
-    # 4. Parkinson Volatility: Measure of intraday dispersion
-    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
-    range_inv = 1.0 / (parkinson.rolling(20).mean() + 1e-6)
-    
-    # 5. Composite signal: Multiplicative interaction between momentum, gap, and liquidity friction
-    # Z-scoring components ensures no single outlier dominates the composite ranking
-    norm_resid = ZSCORE(resid_ret) + ZSCORE(gap) - 0.5 * ZSCORE(cs_spread)
-    raw_signal = norm_resid * range_inv
+    # 1. Macro Regime Adjustment: Scaled inverse volatility from oil and currency to protect alpha
+    # Using rolling 60-day window to maintain adaptive regime sensitivity without excessive noise
+    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
+    oil_vol = (brent / brent.shift(1) - 1.0).rolling(60).std()
+    regime_adj = 1.0 / (fx_vol + oil_vol + 1e-4)
 
-    # 6. Regime-Modulation: Bias signal by USDRUB trend, normalized by FX volatility
-    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
-    fx_vol = TS_STD(usdrub.pct_change(), 60) + 1e-9
-    regime_modulated = raw_signal * (1.0 + RANK(usd_trend / fx_vol))
+    # 2. Institutional Flow: VWAP divergence scaled by value turnover
+    # Captures price-volume pressure indicative of institutional accumulation
+    vwap_div = (close / (vwap + 1e-6)) - 1.0
+    vwap_signal = vwap_div * RANK(val)
 
-    # 7. Smoothing: Use a 40-day window to balance turnover and signal persistence
-    smoothed_signal = DECAYLINEAR(regime_modulated, 40)
-    
-    # 8. Volatility Normalization: Final stage to mitigate drawdown inconsistency
-    final_signal = smoothed_signal / (TS_STD(smoothed_signal, 20) + 1e-9)
-    
-    # Normalize cross-sectionally for stable ranking input
-    return ZSCORE(final_signal)+    # 3. Residual Momentum: Idiosyncratic component with long decay to ensure persistence
+    # 252-day window filters out noise while keeping the signal structural
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 252)
+
+    # 4. Volatility Normalization: Parkinson range reflects intraday dispersion better than return volatility
+    # Using EMA to smooth the volatility proxy and reduce signal flickering
+    park = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
+    vol_proxy = EMA(park, 60)
+
+    # 5. Composite Alpha Construction
+    # Combined signal with momentum dominance; micro-signal acts as a correction
+    raw_signal = (momentum - 0.2 * vwap_signal) * regime_adj
+    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
+
+    # 6. Final cross-sectional normalization consistent with book constraints
+    # ZSCORE removes cross-sectional mean/std bias before turning into ranks
+    return RANK(ZSCORE(scaled_signal))
```

