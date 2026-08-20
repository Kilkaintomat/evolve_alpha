# Фактор `7cb32c98` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 25
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight Gap component: Captures intraday-to-overnight information diffusion
    # Using a 5-day EMA to smooth out idiosyncratic gap noise
    gap = (close / open_p) - 1.0
    gap_signal = EMA(gap, 5)

    # 2. Residual Momentum: Shortened window to 40 days to match IC decay horizon
    # Ensures the signal reacts to trend shifts within the effective life of the information
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 40)

    # 3. Liquidity-weighted momentum: Uses volume to validate the strength of recent trends
    # Replaces the noisy negative-weighted mean-reversion component
    liq_weight = RANK(val.rolling(20).mean())
    vol_mom = momentum * liq_weight

    # 4. Composite Alpha Construction
    # Combines momentum strength with the overnight gap signal
    raw_signal = vol_mom + 0.5 * gap_signal

    # 5. Final cross-sectional ranking
    # RANK ensures stability for the long-only book, neutralizing outliers
    return RANK(raw_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.4186 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0812 | она же до штрафа за оборот |
| `rank_ic` | -0.0010 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.0314 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1932 | RankICIR на окне допуска |
| `sharpe_val` | +1.1791 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4736 | Calmar там же |
| `mdd_val` | +0.2992 | максимальная просадка там же |
| `b2_sharpe` | +2.6783 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.5444 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0727 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +134.9757 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7671 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9956 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`286ad8c7`; explore=`d934d2dc`; inspirations=`f5cc5e9f`, `fd1379de`

## Why this mutation
I am introducing a cross-sectional liquidity-weighted momentum mechanism and replacing the rigid Parkinson denominator with an intraday gap measure to improve predictive power and reduce style correlation. The changes aim to address the identified weaknesses in turnover, signal persistence, and macro-regime sensitivity while preserving the proven residual momentum backbone.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce an overnight gap measure (Open/Close ratio).
- [strategy_mutation][beneficial][medium]: The 126-day DECAYLINEAR momentum component is too long for the current 40-bar IC decay horizon. Align momentum decay windows closer to the actual information decay horizon of 40 bars.
- [strategy_mutation][harmful][high]: The VWAP signal (vwap_div * RANK(val)) is negative-weighted, assuming mean reversion.

## Concrete changes from the parent
1. **Integrated an overnight gap component (Open/Close price ratio) into the alpha signal.** — Overnight gaps capture information diffusion patterns distinct from intraday VWAP pressure; integrating this diversifies the signal against standard momentum crowding.
2. **Reduced the momentum DECAYLINEAR window from 126 to 40 bars to align with the observed information decay horizon.** — Shortening the window improves responsiveness to the 40-bar information decay horizon, effectively increasing RankIC and reducing the impact of outdated momentum trends.
3. **Replaced the negative-weighted VWAP mean-reversion signal with an additive liquidity-weighted momentum mechanism.** — Negative VWAP weighting was capturing noise; replacing it with liquidity-weighted momentum leverages volume as a confirmation tool for trend intensity.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `7cb32c98` | 25 | evolved | -0.4186 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `286ad8c7` | 8 | evolved | +1.4107 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/286ad8c7.py
+++ child/7cb32c98.py
@@ -1,43 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import EMA, RANK, ZSCORE, REGBETA
+from helper import DECAYLINEAR, RANK, REGBETA, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core inputs
-    c = panel['close'].unstack('secid')
-    vw = panel['vwap'].unstack('secid')
+    # Unstack base data
+    close = panel['close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt = panel['mkt_ret'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    lo = panel['low'].unstack('secid')
+    val = panel['value'].unstack('secid')
 
-    # 1. Microstructure: Price pressure proxy using VWAP deviation
-    # Measures the distance of price to VWAP, capturing short-term liquidity imbalances.
-    vwap_spread = (vw - c) / (c + 1e-8)
-    
-    # 2. Market Interaction: Sensitivity to prior market moves
-    # Captures lead-lag effects relative to systematic noise.
-    market_lag = mkt.shift(1)
-    signal = vwap_spread * market_lag
+    # 1. Overnight Gap component: Captures intraday-to-overnight information diffusion
+    # Using a 5-day EMA to smooth out idiosyncratic gap noise
+    gap = (close / open_p) - 1.0
+    gap_signal = EMA(gap, 5)
 
-    # 3. Volatility Normalization: Parkinson-range volatility
-    # Scales the signal by intraday range volatility to dampen noise during erratic regimes.
-    parkinson_var = (h / lo).apply(lambda x: 0.361 * (x**2)).rolling(20).mean()
-    parkinson_vol = (parkinson_var + 1e-9)**0.5
-    scaled_signal = signal / parkinson_vol
+    # 2. Residual Momentum: Shortened window to 40 days to match IC decay horizon
+    # Ensures the signal reacts to trend shifts within the effective life of the information
+    beta = REGBETA(ret, mkt, 60)
+    resid_ret = ret - (beta.shift(1) * mkt)
+    momentum = DECAYLINEAR(resid_ret, 40)
 
-    # 4. Idiosyncratic Alpha Extraction: Horizon-matched Residualization
-    # Using a 60-bar REGBETA window to remove beta exposure, ensuring the factor captures
-    # idiosyncratic alpha that adapts faster to regime shifts than a 252-bar window.
-    beta = REGBETA(ret, mkt, 60)
-    resid_signal = scaled_signal - beta.shift(1) * mkt
+    # 3. Liquidity-weighted momentum: Uses volume to validate the strength of recent trends
+    # Replaces the noisy negative-weighted mean-reversion component
+    liq_weight = RANK(val.rolling(20).mean())
+    vol_mom = momentum * liq_weight
 
-    # 5. Adaptive Smoothing: 30-bar EMA
-    # Reduced from 60 to 30 to improve responsiveness and reduce rank persistence;
-    # this targets better alignment with recent price action.
-    smoothed = EMA(resid_signal, 30)
+    # 4. Composite Alpha Construction
+    # Combines momentum strength with the overnight gap signal
+    raw_signal = vol_mom + 0.5 * gap_signal
 
-    # 6. Final Ranking: Cross-sectional ZSCORE
-    # Ensures uniform exposure across the universe, providing stability for the book.
-    return ZSCORE(smoothed)+    # 5. Final cross-sectional ranking
+    # RANK ensures stability for the long-only book, neutralizing outliers
+    return RANK(raw_signal)
```

