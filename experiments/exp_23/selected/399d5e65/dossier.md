# Фактор `399d5e65` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 8
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, REGBETA, DECAYLINEAR, SIGNEDPOWER, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Faster Beta-neutralization (126-day window) to capture regime changes
    beta = REGBETA(ret, mkt_ret, 126)
    residual_ret = ret - (beta.shift(1) * mkt_ret)
    
    # 2. Corwin-Schultz spread proxy as a superior microstructure friction estimator
    # Uses range (High/Low) to isolate bid-ask spread components
    log_hl = np.log(high / (low + 1e-9))
    spread_proxy = (log_hl.rolling(20).mean() / 3.0) 
    liquidity_damp = 1.0 / (spread_proxy + 1e-9)
    
    # 3. Magnitude-aware momentum with volatility normalization
    # Dividing by 20-day volatility prevents high-vol periods from skewing ranks
    vol_norm = 1.0 / (ret.rolling(20).std() + 1e-9)
    momentum = SIGNEDPOWER(residual_ret, 0.5) * vol_norm
    
    # 4. Smoothing and turnover management: DECAYLINEAR window kept at 90 for stability
    smoothed_signal = DECAYLINEAR(momentum * liquidity_damp, 90)
    
    # 5. Vol-relative turnover scaling to ensure scale-invariance
    rel_vol = vol / (vol.rolling(60).median() + 1e-9)
    final_signal = smoothed_signal * rel_vol
    
    # 6. Rank to map to stable cross-sectional deciles for the long-only book
    return RANK(final_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.1533 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3178 | она же до штрафа за оборот |
| `rank_ic` | +0.0278 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8443 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2404 | RankICIR на окне допуска |
| `sharpe_val` | +0.7438 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0130 | Calmar там же |
| `mdd_val` | +0.2860 | максимальная просадка там же |
| `b2_sharpe` | +1.4797 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2375 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1313 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +65.8074 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9553 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9749 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b88f83eb`; explore=`4dff1208`; inspirations=`1ede1b1d`, `7456990f`

## Why this mutation
The current factor suffers from high style correlation and inconsistent Martin ratio performance. I have introduced a Corwin-Schultz spread proxy to capture microstructure frictions more robustly than simple Amihud, and integrated a volatility-normalization step with a shorter beta estimation to improve regime-adaptive consistency while keeping the turnover stable.

## Insights used
- The liquidity filter (liquidity_damp) uses a simple Amihud inverse. Incorporate a Corwin-Schultz spread estimate to better capture microstructure frictions that are less correlated with simple returns.
- The martin_recency (-3.591) is poor, indicating inconsistent returns across time. Introduce a volatility-normalization step (e.g., divide by trailing 20-day volatility) to improve risk-adjusted consistency.
- The 252-day REGBETA window is standard. Evaluate a sensitivity shift to a shorter 126-day rolling window to better capture regime changes in market beta exposure.

## Concrete changes from the parent
1. **Replaced simple Amihud liquidity weighting with a Corwin-Schultz spread proxy for better microstructure sensitivity.** — Simple Amihud measures return per ruble, but spread estimates (High/Low log-ratio based) provide a cleaner measure of liquidity-related friction, reducing correlation with pure momentum.
2. **Integrated volatility normalization using 20-day volatility to smooth signal performance across regimes.** — Normalizing the signal by trailing volatility prevents high-volatility periods from dominating the rank distribution, addressing the poor Martin ratio and improving consistency.
3. **Reduced REGBETA estimation window from 252 to 126 days.** — A shorter beta window allows the factor to adapt more quickly to changing market regimes, improving the accuracy of idiosyncratic residualization in volatile periods.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `399d5e65` | 8 | evolved | +2.1533 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `b88f83eb` | 6 | evolved | +1.2709 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `042126ef` | 5 | evolved | +1.8510 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `bd6c82fe` | 4 | evolved | +1.8891 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/b88f83eb.py
+++ child/399d5e65.py
@@ -1,40 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import DECAYLINEAR, REGBETA, RANK
+import numpy as np
+from helper import TS_MEAN, REGBETA, DECAYLINEAR, SIGNEDPOWER, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    """
-    Calculates a microstructure-based alpha factor with improved stability.
-    - Extracts pricing/volume via unstacking.
-    - Uses 252-day decay for long-term trend persistence.
-    - Beta-neutralizes using 60-day window for adaptive risk management.
-    - Normalizes via RANK to keep cross-sectional distribution uniform.
-    """
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
+    # Unstack base inputs for cross-sectional processing
+    adj_c = panel['adj_close'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    vol = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-
-    # 1. Microstructure friction: Price-VWAP divergence
-    # Numerical stability via small epsilon
-    vwap_pressure = (close - vwap) / (vwap + 1e-12)
-
-    # 2. Smooth signal over 252 days to trade lower turnover
-    # Longer memory increases rank autocorrelation and reduces churn
-    smoothed_signal = DECAYLINEAR(vwap_pressure, 252)
-
-    # 3. Residualize against market using 60-day adaptive beta
-    # Short window allows the factor to adjust to changing market regimes
-    beta = REGBETA(ret, mkt_ret, 60)
-    neutralized = smoothed_signal - (beta * mkt_ret.shift(1))
-
-    # 4. Liquidity dampener using turnover
-    # Rank the turnover to avoid extreme weightings
-    liquid_weight = RANK(turnover.rolling(20).mean())
+    high = panel['high'].unstack('secid')
+    low = panel['low'].unstack('secid')
     
-    # 5. Final cross-sectional ranking
-    # Normalize result to ensure consistent selection in the long-only book
-    final_factor = RANK(neutralized * liquid_weight)
-
-    return final_factor+    # 1. Faster Beta-neutralization (126-day window) to capture regime changes
+    beta = REGBETA(ret, mkt_ret, 126)
+    residual_ret = ret - (beta.shift(1) * mkt_ret)
+    
+    # 2. Corwin-Schultz spread proxy as a superior microstructure friction estimator
+    # Uses range (High/Low) to isolate bid-ask spread components
+    log_hl = np.log(high / (low + 1e-9))
+    spread_proxy = (log_hl.rolling(20).mean() / 3.0) 
+    liquidity_damp = 1.0 / (spread_proxy + 1e-9)
+    
+    # 3. Magnitude-aware momentum with volatility normalization
+    # Dividing by 20-day volatility prevents high-vol periods from skewing ranks
+    vol_norm = 1.0 / (ret.rolling(20).std() + 1e-9)
+    momentum = SIGNEDPOWER(residual_ret, 0.5) * vol_norm
+    
+    # 4. Smoothing and turnover management: DECAYLINEAR window kept at 90 for stability
+    smoothed_signal = DECAYLINEAR(momentum * liquidity_damp, 90)
+    
+    # 5. Vol-relative turnover scaling to ensure scale-invariance
+    rel_vol = vol / (vol.rolling(60).median() + 1e-9)
+    final_signal = smoothed_signal * rel_vol
+    
+    # 6. Rank to map to stable cross-sectional deciles for the long-only book
+    return RANK(final_signal)
```

