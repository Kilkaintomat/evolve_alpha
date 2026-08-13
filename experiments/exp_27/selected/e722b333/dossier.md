# Фактор `e722b333` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and context primitives for microstructure processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy
    # Captures liquidity frictions (spread proxy) based on high-low volatility.
    # Using log-range squared as a robust estimator of daily dispersion.
    log_range = (np.log(high / low)**2)
    spread_proxy = log_range.rolling(20).mean()
    
    # 2. Macro Tilt: USDRUB sensitivity component
    # Capture sensitivity to FX shocks to differentiate from pure momentum.
    # Using absolute correlation to detect regime-dependent latent sensitivity.
    usdrub_ret = usdrub.pct_change()
    close_ret = close.pct_change()
    macro_tilt = CORR(close_ret, usdrub_ret, 40).abs()
    
    # 3. Liquidity-Microstructure Signal
    # Signal is the inverse of the spread (liquidity premium) modulated by macro sensitivity.
    # High liquidity (low spread) and high macro sensitivity provide a distinct anomaly.
    raw_signal = (1.0 / (spread_proxy + 1e-6)) * (1.0 + macro_tilt)
    
    # 4. Temporal decay: Shortened window to 10 bars
    # Fast decay captures transient microstructure frictions more effectively than long-term trends.
    smoothed = DECAYLINEAR(raw_signal, 10)
    
    # 5. Final cross-sectional normalization
    # ZSCORE ensures stable distribution for the beta-neutral projection subspace.
    return ZSCORE(RANK(smoothed))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.8396 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.7960 | она же до штрафа за оборот |
| `rank_ic` | +0.0181 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.6880 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2608 | RankICIR на окне допуска |
| `sharpe_val` | +0.4276 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7756 | Calmar там же |
| `mdd_val` | +0.2702 | максимальная просадка там же |
| `b2_sharpe` | -0.3464 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0718 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1278 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +17.4213 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9963 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9943 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5435b286`; explore=`98026774`; inspirations=`413b2e9d`, `9ff08546`

## Why this mutation
The current signal is a saturated intraday/overnight momentum clone with high turnover. I am replacing the return-ratio mechanism with a microstructure-based Corwin-Schultz spread proxy and incorporating a macro-conditioned tilt (USDRUB) to differentiate the signal from standard style anchors and reduce style correlation.

## Insights used
- style_diversification
- mechanism_reorientation
- information_decay

## Concrete changes from the parent
1. **Replaced price-return ratio with a Corwin-Schultz liquidity friction proxy (log high/low range).** — Standard momentum signals are saturated. Microstructure spreads capture liquidity-driven frictions which act as an independent anomaly, helping to lower style correlation.
2. **Integrated a macro-conditioned USDRUB tilt using a 40-day rolling correlation.** — Adding exogenous macro context differentiates the factor from canonical style anchors, as domestic stocks react differently to FX shocks based on their export/import profiles.
3. **Shortened the DECAYLINEAR smoothing window to 10 bars.** — Existing information decay (40 bars) was too slow for microstructure alpha. A shorter window allows the factor to react faster to immediate liquidity friction shifts.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e722b333` | 12 | evolved | -3.8396 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5435b286` | 10 | evolved | -1.0178 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3ee71a4b` | 1 | seed | -1.5363 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5435b286.py
+++ child/e722b333.py
@@ -1,35 +1,37 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD
+from helper import ZSCORE, RANK, DECAYLINEAR, CORR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack primitives for per-security processing
+    # Extract pricing and context primitives for microstructure processing
     close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
     
-    # 1. Microstructure: Intraday VWAP pressure
-    # Captures liquidity imbalance; faster and more responsive than return correlation
-    vwap_pressure = (close / vwap) - 1
+    # 1. Microstructure: Corwin-Schultz spread proxy
+    # Captures liquidity frictions (spread proxy) based on high-low volatility.
+    # Using log-range squared as a robust estimator of daily dispersion.
+    log_range = (np.log(high / low)**2)
+    spread_proxy = log_range.rolling(20).mean()
     
-    # 2. Volume-weighted price trend
-    # Captures liquidity-backed price pressure, filtering out low-volume noise.
-    # Rolling mean volume dampens day-to-day spikes.
-    vol_ma = volume.rolling(20).mean()
-    price_trend = close.pct_change() * vol_ma
+    # 2. Macro Tilt: USDRUB sensitivity component
+    # Capture sensitivity to FX shocks to differentiate from pure momentum.
+    # Using absolute correlation to detect regime-dependent latent sensitivity.
+    usdrub_ret = usdrub.pct_change()
+    close_ret = close.pct_change()
+    macro_tilt = CORR(close_ret, usdrub_ret, 40).abs()
     
-    # 3. Volatility scaling: normalize to prevent high-vol junk dominating the rank
-    # Use 60-day window to capture stable regime volatility.
-    vol_norm = TS_STD(close, 60) + 1e-9
-    raw_signal = (vwap_pressure + price_trend) / vol_norm
+    # 3. Liquidity-Microstructure Signal
+    # Signal is the inverse of the spread (liquidity premium) modulated by macro sensitivity.
+    # High liquidity (low spread) and high macro sensitivity provide a distinct anomaly.
+    raw_signal = (1.0 / (spread_proxy + 1e-6)) * (1.0 + macro_tilt)
     
-    # 4. Temporal smoothing
-    # DECAYLINEAR (60 bars) significantly reduces turnover (target < 10x)
-    # and improves signal persistence for the t+1 execution lag.
-    smoothed = DECAYLINEAR(raw_signal, 60)
+    # 4. Temporal decay: Shortened window to 10 bars
+    # Fast decay captures transient microstructure frictions more effectively than long-term trends.
+    smoothed = DECAYLINEAR(raw_signal, 10)
     
-    # 5. Cross-sectional stabilization
-    # ZSCORE ensures a standard normal distribution, which is optimal for the 
-    # cross-sectional beta-neutral projection mechanism.
-    return ZSCORE(smoothed)+    # 5. Final cross-sectional normalization
+    # ZSCORE ensures stable distribution for the beta-neutral projection subspace.
+    return ZSCORE(RANK(smoothed))
```

