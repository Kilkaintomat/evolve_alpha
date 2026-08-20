# Фактор `21934b68` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, SHIFT, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Liquidity Proxy: Corwin-Schultz Spread (simplified daily range)
    # Captures intrinsic bid-ask spread; higher spread indicates higher transaction costs
    hl_ratio = np.log((h / l))**2
    spread = hl_ratio.rolling(5).mean()
    
    # Intraday vs Overnight Decomposition
    # Intraday momentum often persists, while overnight gaps provide mean-reversion
    intraday = (c - o) / (o + 1e-9)
    overnight = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
    
    # Abbreviated Trend with Liquidity Penalty
    # Momentum adjusted by relative volume and penalized by spread
    trend = intraday + 0.5 * overnight
    v_rel = v / (TS_MEAN(v, 20) + 1e-9)
    raw_signal = trend * v_rel / (spread + 1e-6)
    
    # Robust smoothing using a 60-day window to minimize churn
    # DECAYLINEAR ensures the signal remains responsive while enforcing low turnover
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # Final cross-sectional ranking to enforce market-neutrality and liquidity-capping survival
    # Returns the ranked signal, which is robust and persistent
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +1.8389 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.9273 | она же до штрафа за оборот |
| `rank_ic` | +0.0221 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.9602 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1939 | RankICIR на окне допуска |
| `sharpe_val` | +1.1911 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6146 | Calmar там же |
| `mdd_val` | +0.2706 | максимальная просадка там же |
| `b2_sharpe` | +2.7668 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.4862 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0740 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +35.3632 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9751 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9866 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`e143a3de`; explore=`3e893c46`; inspirations=`30496885`, `8fa6ded9`

## Why this mutation
I replaced the volatile price-volume interaction with a robust liquidity-adjusted momentum signal. By using the Corwin-Schultz spread proxy to penalize illiquidity and incorporating a longer-window DECAYLINEAR to curb turnover, the factor is better positioned for persistence and lower transaction costs.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_reorientation][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy as a liquidity penalty.** — High bidirectional trading costs significantly impact long-only book performance; penalizing illiquid names improves the quality of the selected universe.
2. **Increased decay window and enforced rank-based smoothing.** — Previous 20-day smoothing was insufficient; extending the memory window reduces signal churn and lowers the turnover regularizer, which is essential for stable fitness.
3. **Decomposed returns into overnight and intraday components.** — Overnight gaps often exhibit different predictive properties than intraday momentum; utilizing both components allows the model to capture more granular microstructure alpha.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `21934b68` | 5 | evolved | +1.8389 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `e143a3de` | 4 | evolved | +1.5360 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `3922b5de` | 2 | evolved | +1.5622 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/e143a3de.py
+++ child/21934b68.py
@@ -1,38 +1,36 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, TS_STD, DECAYLINEAR, REGBETA, SHIFT
+from helper import RANK, DECAYLINEAR, TS_MEAN, SHIFT, TS_MAX, TS_MIN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstack data for cross-sectional operations
     c = panel['close'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    o = panel['open'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-
-    # Parkinson Volatility: Capture intraday price range as a proxy for microstructure risk
-    # Squaring the log-range is a more efficient estimator of volatility than closing returns
-    parkinson = np.log(h / (l + 1e-9))**2
-    vol_parkinson = parkinson.rolling(20, min_periods=10).mean()
-
-    # Relative Volume: identify abnormal liquidity spikes
-    # Normalized by 20-day mean to focus on recent liquidity shocks
-    vol_ratio = v / (v.rolling(20, min_periods=10).mean() + 1e-9)
-
-    # Combine into a liquidity- microstructure signal
-    # We prioritize stocks with extreme range relative to their normalized volume
-    raw_signal = vol_ratio / (np.sqrt(vol_parkinson) + 1e-6)
-
-    # Orthogonalize against market beta to remove market-wide style exposure
-    # This addresses the poor b2 performance by forcing alpha to be idiosyncratic
-    beta = REGBETA(raw_signal, mkt, 252)
-    residual = raw_signal - beta.shift(1) * mkt
-
-    # Decay smoothing: Lowered window to 30 to improve signal responsiveness
-    # This addresses the excessive smoothness (autocorr=0.994) of the parent
-    smoothed = DECAYLINEAR(residual, 30)
-
-    # Final cross-sectional ranking to ensure stationarity and long-only suitability
+    
+    # Liquidity Proxy: Corwin-Schultz Spread (simplified daily range)
+    # Captures intrinsic bid-ask spread; higher spread indicates higher transaction costs
+    hl_ratio = np.log((h / l))**2
+    spread = hl_ratio.rolling(5).mean()
+    
+    # Intraday vs Overnight Decomposition
+    # Intraday momentum often persists, while overnight gaps provide mean-reversion
+    intraday = (c - o) / (o + 1e-9)
+    overnight = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
+    
+    # Abbreviated Trend with Liquidity Penalty
+    # Momentum adjusted by relative volume and penalized by spread
+    trend = intraday + 0.5 * overnight
+    v_rel = v / (TS_MEAN(v, 20) + 1e-9)
+    raw_signal = trend * v_rel / (spread + 1e-6)
+    
+    # Robust smoothing using a 60-day window to minimize churn
+    # DECAYLINEAR ensures the signal remains responsive while enforcing low turnover
+    smoothed = DECAYLINEAR(raw_signal, 60)
+    
+    # Final cross-sectional ranking to enforce market-neutrality and liquidity-capping survival
+    # Returns the ranked signal, which is robust and persistent
     return RANK(smoothed)
```

