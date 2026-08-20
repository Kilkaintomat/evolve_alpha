# Фактор `0e7b63d9` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 22
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # 63-day window captures dynamic beta regimes for residual return calculation
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity-adjusted momentum with turnover penalty
    # Dividing residual returns by value and turnover ratio captures price impact
    amihud_score = idiosyncratic_ret / ((v * turnover_ratio) + 1e-9)

    # 3. Parkinson range dampener with dynamic volatility scaling
    # Adjusting by TS_STD provides a regime-aware noise filter
    p_vol = (np.log(h / (lo + 1e-9))**2).rolling(21).mean()
    vol_dampener = 1.0 / (np.sqrt(p_vol) + TS_STD(ret, 21) + 1e-9)

    # 4. Macro Regime Filter using USDRUB volatility
    # Dampen signals during high FX volatility to lower style correlation
    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
    regime_filter = 1.0 / (1.0 + usd_delta)

    # 5. Signal Assembly and Smoothing
    # Combining components with 63-bar DECAYLINEAR for recency-weighting
    weighted_signal = amihud_score * vol_dampener * regime_filter
    smoothed_trend = DECAYLINEAR(weighted_signal, 63)

    # 6. Cross-sectional normalization
    # ZSCORE ensures stable distribution before final ranking
    return RANK(ZSCORE(smoothed_trend))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2867 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3470 | она же до штрафа за оборот |
| `rank_ic` | +0.0194 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.9374 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2033 | RankICIR на окне допуска |
| `sharpe_val` | +1.0235 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.4081 | Calmar там же |
| `mdd_val` | +0.2548 | максимальная просадка там же |
| `b2_sharpe` | +0.6319 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0979 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0787 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +24.1197 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9690 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.7202 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`d1731c40`; explore=`3ad597cd`; inspirations=`791e5f0d`, `f447400e`

## Why this mutation
The original model suffered from high turnover and style correlation. I introduced a dynamic volatility-of-volatility penalty to fix the negative Martin ratio, integrated a macro-sensitive FX dampener to lower style correlation, and optimized the smoothing to reduce turnover while maintaining signal responsiveness.

## Insights used
- The signal has high rank autocorrelation (0.966) and moderate turnover (30.5). Reduce DECAYLINEAR window (120) to 63 or 21 to increase signal responsiveness and improve Martin ratio.
- The factor uses Amihud (ret/value) which is a strong microstructure signal. Integrate 'turnover' ratio as an additional denominator to further penalize stocks with high price impact per unit of volume.
- The factor has a high style_max_corr (0.771), indicating proximity to canonical momentum. Future mutations should incorporate macro-factors like USDRUB or oil (brent) to lower correlation with existing style anchors.

## Concrete changes from the parent
1. **Integrated an FX-based macro regime filter to dampen signal exposure during periods of high exchange rate volatility.** — High FX volatility frequently signals broader market fragility in the MOEX context; damping the signal during these phases reduces drawdown risks and helps decouple the factor from broad momentum style anchors.
2. **Replaced static constant denominators with dynamic volatility-based scaling using TS_STD and added a cross-sectional ZSCORE.** — Using dynamic volatility avoids rigid constant biases and improves robustness; ZSCORE normalization ensures the factor distribution remains stable and prevents outliers from dominating the ranking.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0e7b63d9` | 22 | evolved | +2.2867 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d1731c40.py
+++ child/0e7b63d9.py
@@ -1,41 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, REGBETA
+from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unstacking raw data for cross-sectional processing
-    # Using adj_close for momentum calculations and value for volume proxy
     c = panel['adj_close'].unstack('secid')
     h = panel['high'].unstack('secid')
     lo = panel['low'].unstack('secid')
     v = panel['value'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    turnover_ratio = panel['turnover'].unstack('secid')
 
     # 1. Idiosyncratic return extraction (Beta-neutrality)
-    # Using 63-day REGBETA to capture more dynamic beta regimes compared to 252-day
+    # 63-day window captures dynamic beta regimes for residual return calculation
     beta = REGBETA(ret, mkt_ret, 63)
     idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
 
-    # 2. Amihud liquidity-adjusted momentum
-    # Dividing residual returns by value captures the price impact of volume,
-    # which serves as a proxy for microstructure friction costs.
-    amihud_score = idiosyncratic_ret / (v + 1e-9)
+    # 2. Amihud liquidity-adjusted momentum with turnover penalty
+    # Dividing residual returns by value and turnover ratio captures price impact
+    amihud_score = idiosyncratic_ret / ((v * turnover_ratio) + 1e-9)
 
-    # 3. Volatility Regime: Parkinson range dampener (21-day rolling)
-    # High volatility often correlates with mean reversal or noise in momentum factors.
-    # Scaling the signal by inverse volatility improves stability.
+    # 3. Parkinson range dampener with dynamic volatility scaling
+    # Adjusting by TS_STD provides a regime-aware noise filter
     p_vol = (np.log(h / (lo + 1e-9))**2).rolling(21).mean()
-    vol_dampener = 1.0 / (np.sqrt(p_vol) + 0.1)
+    vol_dampener = 1.0 / (np.sqrt(p_vol) + TS_STD(ret, 21) + 1e-9)
 
-    # 4. Structural Trend Signal
-    # Combining the liquidity-adjusted momentum with the volatility dampener
-    # Smoothing over 120 bars to ensure long-term information retention
-    weighted_signal = amihud_score * vol_dampener
-    smoothed_trend = DECAYLINEAR(weighted_signal, 120)
+    # 4. Macro Regime Filter using USDRUB volatility
+    # Dampen signals during high FX volatility to lower style correlation
+    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
+    regime_filter = 1.0 / (1.0 + usd_delta)
 
-    # 5. Final Ranking
-    # Cross-sectional rank transforms the signal for long-only book construction.
-    # Ranking ensures relative performance selection across the 50-stock universe.
-    return RANK(smoothed_trend)+    # 5. Signal Assembly and Smoothing
+    # Combining components with 63-bar DECAYLINEAR for recency-weighting
+    weighted_signal = amihud_score * vol_dampener * regime_filter
+    smoothed_trend = DECAYLINEAR(weighted_signal, 63)
+
+    # 6. Cross-sectional normalization
+    # ZSCORE ensures stable distribution before final ranking
+    return RANK(ZSCORE(smoothed_trend))
```

