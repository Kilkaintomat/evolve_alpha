# Фактор `cdcd9f3e` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1; знак полного IC расходится с торгуемым хвостом, вердикт не выносится
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for microstructure and flow analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Volatility-normalized Overnight Gap
    # Normalize by daily range (High-Low) to filter out noise-induced gaps
    price_range = (high - low) + 1e-9
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    vol_norm_gap = gap / (price_range + 1e-9)

    # 2. Amihud-based liquidity filter (Return volatility / Turnover)
    # Captures price impact per unit of liquidity, serving as a friction proxy
    amihud = abs(ret) / (value + 1e-9)

    # 3. Microstructure signal: VWAP-to-Close deviation
    # Measures institutional pressure over the trading day
    vwap = panel['vwap'].unstack('secid')
    pressure = (close - vwap) / (close + 1e-9)

    # 4. Integrate components using additive ranking to ensure cross-sectional stability
    # Rank components individually before combination to prevent outlier dominance
    signal = RANK(vol_norm_gap) + RANK(pressure) - RANK(amihud)

    # 5. Smoothing and Persistence
    # Using a 45-bar DECAYLINEAR to balance signal decay and turnover management
    smoothed = DECAYLINEAR(signal, 45)

    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.3465 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2953 | она же до штрафа за оборот |
| `rank_ic` | +0.0096 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.2732 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0040 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2075 | RankICIR на окне допуска |
| `sharpe_val` | +0.7266 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1291 | Calmar там же |
| `mdd_val` | +0.2522 | максимальная просадка там же |
| `b2_sharpe` | +0.1830 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0218 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0560 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +20.4602 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9935 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9878 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1103373a`; explore=`180d647e`; inspirations=`c1e6987e`, `a1b6756c`

## Why this mutation
I am shifting the focus from high-churn macro-conditioned signals to robust microstructure anomalies. By replacing unstable multiplicative macro-tilts with cross-sectionally consistent rank-based components and normalizing gaps with price-range volatility, I expect to improve IC stability and reduce turnover costs.

## Insights used
- The macro-conditioning factor fx_corr causes sign instability by multiplying the entire rank-based alpha, leading to negative fitness.
- Introduce price-range volatility (High-Low) as a denominator for the gap signal to normalize for market noise, as the current gap signal is prone to outliers.
- Incorporate a liquidity-normalized Amihud proxy (abs(ret)/value) to filter against low-liquidity spikes that contaminate the alpha calculation.

## Concrete changes from the parent
1. **Replaced multiplicative macro-conditioning with rank-normalized additive components.** — Multiplicative factors often lead to regime-specific volatility and sign instability; converting to additive rank components ensures the final factor remains robust and consistent across the cross-section.
2. **Implemented volatility-normalized gap signal using daily High-Low range.** — Raw gaps are noisy; normalizing by trailing price range (volatility) filters out noise and ensures the signal captures genuine structural price gaps rather than intraday volatility spikes.
3. **Added an Amihud-based liquidity filter.** — Integrating an Amihud proxy (return amplitude over turnover) helps control for low-liquidity spikes that often contaminate microstructure signals, improving the overall signal-to-noise ratio.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `cdcd9f3e` | 12 | evolved | -0.3465 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `1103373a` | 7 | evolved | +0.4039 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2b6d91ef` | 6 | evolved | -0.1027 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `7a570f2c` | 5 | evolved | -1.9986 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/1103373a.py
+++ child/cdcd9f3e.py
@@ -1,36 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, CORR, DECAYLINEAR, ZSCORE, TS_STD, SIGNEDPOWER, SHIFT
+from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and volume data to compute microstructure and momentum signals
-    c = panel['close'].unstack('secid')
-    v = panel['volume'].unstack('secid')
+    # Unpack core data for microstructure and flow analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    value = panel['value'].unstack('secid')
 
-    # 1. Rank-based Momentum (Slow, stable trend component)
-    # Using a 60-day window provides a stable signal that is less prone to day-to-day noise
-    momentum = RANK(c) - RANK(SHIFT(c, 60))
+    # 1. Volatility-normalized Overnight Gap
+    # Normalize by daily range (High-Low) to filter out noise-induced gaps
+    price_range = (high - low) + 1e-9
+    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
+    vol_norm_gap = gap / (price_range + 1e-9)
 
-    # 2. Volume-Price Divergence (Amihud-style liquidity/flow indicator)
-    # High return/volume correlation indicates trend conviction versus exhaustion
-    rank_ret = RANK(ret)
-    rank_vol = RANK(v)
-    v_p_divergence = CORR(rank_ret, rank_vol, 30)
+    # 2. Amihud-based liquidity filter (Return volatility / Turnover)
+    # Captures price impact per unit of liquidity, serving as a friction proxy
+    amihud = abs(ret) / (value + 1e-9)
 
-    # 3. Composite Signal Construction
-    # Blend momentum and microstructure flow to diversify signal origins
-    raw_signal = momentum * 0.6 + v_p_divergence * 0.4
+    # 3. Microstructure signal: VWAP-to-Close deviation
+    # Measures institutional pressure over the trading day
+    vwap = panel['vwap'].unstack('secid')
+    pressure = (close - vwap) / (close + 1e-9)
 
-    # 4. Volatility Management
-    # Use SIGNEDPOWER to dampen outlier influence, preventing high-volatility names from dominating
-    vol_proxy = TS_STD(ret, 20)
-    vol_adj = SIGNEDPOWER(raw_signal / (vol_proxy + 1e-9), 0.5)
+    # 4. Integrate components using additive ranking to ensure cross-sectional stability
+    # Rank components individually before combination to prevent outlier dominance
+    signal = RANK(vol_norm_gap) + RANK(pressure) - RANK(amihud)
 
-    # 5. Smoothing and Final Ranking
-    # DECAYLINEAR(60) ensures the signal has a long information horizon,
-    # which helps reduce the excessively high signal churn observed in parent models.
-    smoothed = DECAYLINEAR(vol_adj, 60)
+    # 5. Smoothing and Persistence
+    # Using a 45-bar DECAYLINEAR to balance signal decay and turnover management
+    smoothed = DECAYLINEAR(signal, 45)
 
     return RANK(smoothed)
```

