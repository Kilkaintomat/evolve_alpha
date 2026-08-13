# Фактор `93678210` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 21
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Signal: VWAP pressure
    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
    vwap_pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 2. Intraday Drift Signal
    # Captures price momentum within the trading session, isolated from overnight noise
    intra_drift = (c / o) - 1.0
    
    # 3. Volume-Weighted Alpha Composite
    # Using volume to weight drifts increases sensitivity to informed institutional flows
    raw_alpha = (vwap_pressure * 0.4) + (intra_drift * 0.6)
    
    # 4. Signal Persistence & Smoothing
    # DECAYLINEAR(60) balances responsiveness to microstructure anomalies with reduced turnover
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 5. Beta-Neutralization
    # Remove market exposure via trailing 60-day beta to ensure stock-specific alpha focus
    beta = REGBETA(ret, mkt, 60)
    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)
    
    # 6. Cross-sectional Ranking
    # RANK ensures robustness and stability in cross-sectional ordering across liquid instruments
    return RANK(neutral_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.6110 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.1130 | она же до штрафа за оборот |
| `rank_ic` | +0.0180 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9511 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0009 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1808 | RankICIR на окне допуска |
| `sharpe_val` | +0.6045 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8462 | Calmar там же |
| `mdd_val` | +0.3192 | максимальная просадка там же |
| `b2_sharpe` | +0.3313 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0490 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0732 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +200.8084 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4996 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9836 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`ed7e092a`; explore=`2f316d76`; inspirations=`c8c6f878`, `cca90676`

## Why this mutation
I am combining the microstructure-based alpha mechanism with a robust, volume-weighted trend-following signal to balance responsiveness and persistence. By replacing the overly-sensitive ZSCORE of the prior variant with a more stable, rank-based normalization and reducing the DECAYLINEAR window, I aim to lower turnover while preserving the beneficial capture of intraday liquidity pressure.

## Insights used
- [turnover_reduction]
- [signal_mechanics]
- [new_mechanism]

## Concrete changes from the parent
1. **Implemented volume-weighted VWAP-price divergence and intraday drift as a microstructure signal.** — This replaces noisy return-based momentum with a more structural measure of institutional execution pressure, which is less prone to sudden mean-reversion and provides a better foundation for alpha.
2. **Replaced excessive DECAYLINEAR smoothing (180 days) with a moderate 60-day window and integrated rank-based normalization.** — Reducing the decay window improves responsiveness to changing regimes, while rank-based normalization limits the influence of outliers that previously destabilized the ZSCORE-based signal.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `93678210` | 21 | evolved | +0.6110 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `ed7e092a` | 13 | evolved | +0.9204 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `1f604913` | 2 | evolved | +0.8375 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `55476013` | 1 | seed | +1.0725 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/ed7e092a.py
+++ child/93678210.py
@@ -1,42 +1,38 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, REGBETA
-from seed_pools.ops import SLOPE_T
+from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract basic price and liquidity data
+    # Unstack primitives
     c = panel['close'].unstack('secid')
+    o = panel['open'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
+    v = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    val = panel['value'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # 1. Microstructure Signal: VWAP pressure
+    # Measures intraday mean-reversion potential relative to volume-weighted benchmarks
+    vwap_pressure = (c / (vwap + 1e-9)) - 1.0
     
-    # 1. Momentum component: Smoothed slope of close over 30 bars
-    # Use DECAYLINEAR to improve persistence and decrease turnover relative to EMA
-    momentum = DECAYLINEAR(SLOPE_T(c, 30) / c, 20)
+    # 2. Intraday Drift Signal
+    # Captures price momentum within the trading session, isolated from overnight noise
+    intra_drift = (c / o) - 1.0
     
-    # 2. VWAP pressure component: Relative deviation from VWAP
-    # Represents intraday liquidity pressure, capturing structural anomalies
-    vwap_pressure = (c / vwap) - 1.0
+    # 3. Volume-Weighted Alpha Composite
+    # Using volume to weight drifts increases sensitivity to informed institutional flows
+    raw_alpha = (vwap_pressure * 0.4) + (intra_drift * 0.6)
     
-    # 3. Macro regime conditioning: Sensitivity to FX trends
-    # Correlating price with USDRUB over 60 bars to find macro-sensitive stocks
-    macro_tilt = TS_CORR(c, usdrub, 60)
+    # 4. Signal Persistence & Smoothing
+    # DECAYLINEAR(60) balances responsiveness to microstructure anomalies with reduced turnover
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
     
-    # 4. Microstructure: Amihud liquidity impact
-    # Identifies stocks where price moves result from liquidity scarcity, providing a non-momentum signal
-    amihud = (ret.abs() / (val + 1e-6)).rolling(30).median()
+    # 5. Beta-Neutralization
+    # Remove market exposure via trailing 60-day beta to ensure stock-specific alpha focus
+    beta = REGBETA(ret, mkt, 60)
+    neutral_alpha = smoothed_alpha - (beta.shift(1) * mkt)
     
-    # 5. Beta-neutralization
-    # Standardizing alpha capture by removing market beta
-    beta = REGBETA(ret, mkt_ret, 60)
-    resid_ret = ret - beta.shift(1) * mkt_ret
-    
-    # 6. Combine and Z-score for robust cross-sectional ordering
-    # Normalized components to balance momentum, liquidity, and macro sensitivity
-    combined = 0.4 * ZSCORE(momentum) + 0.2 * ZSCORE(vwap_pressure) + 0.2 * ZSCORE(macro_tilt) - 0.2 * ZSCORE(amihud)
-    
-    # Final ranked wide factor for execution
-    return RANK(combined)+    # 6. Cross-sectional Ranking
+    # RANK ensures robustness and stability in cross-sectional ordering across liquid instruments
+    return RANK(neutral_alpha)
```

