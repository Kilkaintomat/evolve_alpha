# Фактор `3fd93053` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 11
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = close.pct_change()

    # 1. Microstructure component: Corwin-Schultz spread proxy
    # Captures liquidity premium; log range is a more robust volatility estimator than standard returns
    log_range = np.log(high / low).clip(lower=1e-6)**2
    micro_signal = log_range.rolling(20).mean()

    # 2. Market regime gate: 40-day return correlation to market
    # More stable than rolling signs, avoids frequent signal flips and reduces churn
    regime_gate = CORR(ret, mkt_ret, 40)

    # 3. Composite signal: interaction between microstructure and regime
    # Scales the liquidity signal by assets sensitivity to general market moves
    raw_signal = micro_signal * (1 + regime_gate)

    # 4. Smoothing: 120-day decay to match the 126-bar fitness block duration
    # High smoothing is essential to reduce the turnover penalty given the 3bp cost
    smoothed = DECAYLINEAR(raw_signal, 120)

    # 5. Cross-sectional transformation: ZSCORE to preserve relative signal strength
    # ZSCORE is often superior to RANK for beta-neutral projection stability
    return ZSCORE(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.3483 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -1.3340 | она же до штрафа за оборот |
| `rank_ic` | -0.0196 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.7083 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2671 | RankICIR на окне допуска |
| `sharpe_val` | +0.1190 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2449 | Calmar там же |
| `mdd_val` | +0.5441 | максимальная просадка там же |
| `b2_sharpe` | -0.1123 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0320 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1331 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +5.7175 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9674 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`613ded6d`; explore=`1d67e6ca`; inspirations=`04060a15`, `9e71cb36`

## Why this mutation
The prior strategy suffered from excessive turnover and a lack of microstructure-specific information, leading to high decay and poor beta-neutral performance. This implementation replaces the noisy regime-sign with a smoother market-correlation gate and introduces Corwin-Schultz microstructure liquidity metrics to provide more durable alpha, balancing responsiveness with lower turnover.

## Insights used
- turnover_optimization
- mechanism_expansion
- signal_mechanics

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy to capture liquidity frictions, replacing purely return-based momentum.** — Microstructure-based signals like Corwin-Schultz provide different information than price returns, reducing style correlation and improving beta-neutral book construction.
2. **Replaced short-window regime signs with a 40-day correlation between asset returns and market returns.** — Correlation-based gates are naturally more stable than rolling signs, reducing signal flip frequency and turnover churn.
3. **Increased DECAYLINEAR smoothing window to 120 bars.** — Matches the 126-bar fitness measurement blocks, directly targeting the turnover penalty and reducing rank churn.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `3fd93053` | 11 | evolved | -1.3483 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/613ded6d.py
+++ child/3fd93053.py
@@ -1,39 +1,33 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, RANK, EMA, SHIFT
+from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract pricing and context data for microstructure analysis
+    # Unpack primitives for signal construction
     close = panel['close'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
-    
-    # 1. Corwin-Schultz spread proxy: estimates bid-ask spread from high/low ratios
-    # High-to-low ratio captures intraday volatility and liquidity depth
-    hl_ratio = (np.log(high / low)**2)
-    spread = hl_ratio.rolling(20).mean()
-    
-    # 2. Volatility normalization: ensure the signal is not dominated by recent volatility spikes
-    # Using rolling standard deviation to normalize the microstructure spread
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     ret = close.pct_change()
-    vol = ret.rolling(20).std()
-    norm_spread = spread / (vol + 1e-6)
-    
-    # 3. Macro conditioning: Brent-trend regime mask
-    # Use a binary sign-based regime mask to reduce sensitivity to energy price outliers
-    brent_trend = (brent / SHIFT(brent, 20)) - 1
-    regime_mask = np.sign(brent_trend)
-    
-    # 4. Signal Construction: Interacting microstructure spread with regime context
-    # The interaction prioritizes liquidity frictions that correlate with macro-trend shifts
-    raw_signal = norm_spread * regime_mask
-    
-    # 5. Smoothing and cross-sectional transformation:
-    # 60-bar EMA suppression of high-frequency noise, combined with RANK for cross-sectional robustness
-    # This matches the institutional rebalancing horizon and stabilizes the B2 book
-    smoothed = EMA(raw_signal, 60)
-    
-    # Return normalized rank for the beta-neutral projection process
-    return RANK(smoothed)+
+    # 1. Microstructure component: Corwin-Schultz spread proxy
+    # Captures liquidity premium; log range is a more robust volatility estimator than standard returns
+    log_range = np.log(high / low).clip(lower=1e-6)**2
+    micro_signal = log_range.rolling(20).mean()
+
+    # 2. Market regime gate: 40-day return correlation to market
+    # More stable than rolling signs, avoids frequent signal flips and reduces churn
+    regime_gate = CORR(ret, mkt_ret, 40)
+
+    # 3. Composite signal: interaction between microstructure and regime
+    # Scales the liquidity signal by assets sensitivity to general market moves
+    raw_signal = micro_signal * (1 + regime_gate)
+
+    # 4. Smoothing: 120-day decay to match the 126-bar fitness block duration
+    # High smoothing is essential to reduce the turnover penalty given the 3bp cost
+    smoothed = DECAYLINEAR(raw_signal, 120)
+
+    # 5. Cross-sectional transformation: ZSCORE to preserve relative signal strength
+    # ZSCORE is often superior to RANK for beta-neutral projection stability
+    return ZSCORE(smoothed)
```

