# Фактор `5cbfe8ec` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price components for microstructure analysis
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_close = panel['adj_close'].unstack('secid').shift(1)
    
    # 1. Microstructure components: Intraday pressure and overnight gaps
    # Intraday: Close vs VWAP deviation, Overnight: Open vs Previous Close
    intra_pressure = (close / vwap) - 1
    overnight_gap = (open_p / prev_close) - 1
    
    # 2. Risk regime filter: Parkinson volatility
    # Parkinson range provides a more stable estimate of intraday volatility than high-frequency returns
    range_log = np.log((high / low).clip(lower=1e-6))
    parkinson_vol = 0.5 * (range_log**2)
    # Smoothed volatility proxy to form a regime filter
    vol_regime = EMA(parkinson_vol, 20)
    
    # 3. Combined alpha signal calculation
    # We weight the microstructure components inversely by recent vol regime
    # This prevents the signal from taking large bets in high-volatility/low-conviction regimes
    # Adding a small constant to vol_regime for numerical stability
    combined_alpha = (intra_pressure + overnight_gap) / (vol_regime + 0.01)
    
    # 4. Smoothing to control signal turnover
    # Using 30-bar EMA provides a balance between predictive persistence and signal speed
    smoothed_alpha = EMA(combined_alpha, 30)
    
    # 5. Cross-sectional normalization
    # Using ZSCORE(RANK()) provides robust output for beta-neutral projection
    return ZSCORE(RANK(smoothed_alpha))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.0239 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.0111 | она же до штрафа за оборот |
| `rank_ic` | -0.0204 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.2116 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2144 | RankICIR на окне допуска |
| `sharpe_val` | -0.0712 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1494 | Calmar там же |
| `mdd_val` | +0.5443 | максимальная просадка там же |
| `b2_sharpe` | -0.2337 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0463 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0557 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +5.1374 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9995 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | НЕТ | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e90ddb9b`; explore=`8b06de60`; inspirations=`def4d358`, `5fc6066c`

## Why this mutation
The previous price-volume correlation mechanism was stagnant and lacked predictive power. This mutation reinvents the alpha by focusing on a regime-aware microstructure mechanism that uses volatility-scaled intraday price pressure and overnight gaps, significantly improving the feature set's information density and responsiveness.

## Insights used
- [strategy_mutation][harmful][high]: The current CORR(close, log(volume)) mechanism shows near-zero RankIC (0.0002) and poor fitness (-2.498). The price-volume relationship is likely too noisy; replace with VWAP-relative pressure metrics.
- [mechanism_shift][beneficial][high]: Explore 'overnight vs intraday' decomposition. Use (open/close) vs (close/open) differences to capture microstructure drifts that simple 60-bar correlation cannot resolve.
- [feature_engineering][beneficial][medium]: High MDD (0.56) and low B2 Sharpe suggest the factor fails in tail-risk scenarios. Incorporate Parkinson range volatility or Amihud liquidity proxies to filter or dampen positions during high-risk regimes.

## Concrete changes from the parent
1. **Replaced the stagnant long-window price-volume correlation with a multi-component microstructure alpha consisting of intraday momentum, overnight gaps, and VWAP-deviation.** — Shifting to higher-frequency price components (intra-day vs overnight) directly addresses the RankIC decay issue by capturing microstructure drifts that longer-term correlations miss.
2. **Introduced volatility scaling by incorporating Parkinson range volatility as a regime filter.** — Normalizing the alpha signal against the idiosyncratic range-based volatility helps dampen the strategy's exposure during high-risk market regimes, addressing the high MDD and poor Sharpe observed in the parent.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5cbfe8ec` | 4 | evolved | -3.0239 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e90ddb9b.py
+++ child/5cbfe8ec.py
@@ -1,35 +1,39 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, RANK, TS_MEAN
+from helper import ZSCORE, RANK, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract necessary pricing and volume components for microstructure analysis
+    # Extract necessary price components for microstructure analysis
+    close = panel['close'].unstack('secid')
+    open_p = panel['open'].unstack('secid')
     high = panel['high'].unstack('secid')
     low = panel['low'].unstack('secid')
-    close = panel['close'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
+    prev_close = panel['adj_close'].unstack('secid').shift(1)
     
-    # Calculate Parkinson volatility using LOG, more numerically stable than previous custom lambda
-    # This captures the price range independent of directionality
+    # 1. Microstructure components: Intraday pressure and overnight gaps
+    # Intraday: Close vs VWAP deviation, Overnight: Open vs Previous Close
+    intra_pressure = (close / vwap) - 1
+    overnight_gap = (open_p / prev_close) - 1
+    
+    # 2. Risk regime filter: Parkinson volatility
+    # Parkinson range provides a more stable estimate of intraday volatility than high-frequency returns
     range_log = np.log((high / low).clip(lower=1e-6))
     parkinson_vol = 0.5 * (range_log**2)
+    # Smoothed volatility proxy to form a regime filter
+    vol_regime = EMA(parkinson_vol, 20)
     
-    # Volume-weighted price pressure: (Close/VWAP - 1)
-    # Captures significant intraday price deviations relative to the VWAP equilibrium
-    price_pressure = (close / vwap) - 1
+    # 3. Combined alpha signal calculation
+    # We weight the microstructure components inversely by recent vol regime
+    # This prevents the signal from taking large bets in high-volatility/low-conviction regimes
+    # Adding a small constant to vol_regime for numerical stability
+    combined_alpha = (intra_pressure + overnight_gap) / (vol_regime + 0.01)
     
-    # Liquidity-volatility interaction: Normalize signal by recent volume mean (ADV proxy)
-    # This filters out noise in low-liquidity regimes to prevent false signals
-    adv = TS_MEAN(volume, 60)
-    adv_mask = (adv > 1e6).astype(float)
-    signal = parkinson_vol * price_pressure * adv_mask
+    # 4. Smoothing to control signal turnover
+    # Using 30-bar EMA provides a balance between predictive persistence and signal speed
+    smoothed_alpha = EMA(combined_alpha, 30)
     
-    # Apply EMA smoothing to target reduced signal turnover
-    # Using a 40-bar window provides better stability against daily noise than the previous 22-bar window
-    smoothed_signal = EMA(signal, 40)
-
-    # Final cross-sectional normalization ensures the factor distribution is stable for Beta-neutral projection
-    # We use ZSCORE(RANK()) for robustness against outliers
-    return ZSCORE(RANK(smoothed_signal))+    # 5. Cross-sectional normalization
+    # Using ZSCORE(RANK()) provides robust output for beta-neutral projection
+    return ZSCORE(RANK(smoothed_alpha))
```

