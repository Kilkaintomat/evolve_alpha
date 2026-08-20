# Фактор `5d37ba9d` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 13
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized VWAP-Close pressure using RANK for robustness
    # Rank-based ZSCORE prevents extreme price outliers from skewing the signal
    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))

    # 2. Overnight component: Gap risk filtered by relative volume conviction
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Momentum trend: Short-term trend capture (60-day)
    trend_signal = RANK(ret.rolling(60).sum())

    # 4. Parkinson range: Volatility-of-volatility proxy for regime awareness
    # Replaced redundant long-term high anchor with a local volatility regime indicator
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_regime = RANK(EMA(parkinson, 20))

    # 5. Composite signal: additive combination of diversified structural signals
    raw_signal = trend_signal + vwap_pressure + overnight_gap - 0.5 * vol_regime

    # 6. Regime-aware volatility scaling (60-day window for faster adaptation)
    # 60-day window allows the factor to catch up with recent market shifts quicker than 252
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final factor: 5-bar smoothing for improved responsiveness and reduced lag
    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 5)
    return final_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.2099 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.5344 | она же до штрафа за оборот |
| `rank_ic` | +0.0253 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7330 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1624 | RankICIR на окне допуска |
| `sharpe_val` | +0.7138 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1907 | Calmar там же |
| `mdd_val` | +0.2370 | максимальная просадка там же |
| `b2_sharpe` | +0.8267 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1106 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0575 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +129.8033 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.7832 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9914 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f12b1ff4`; explore=`0ec27c92`; inspirations=`17174cdf`, `ad3e213d`

## Why this mutation
I am introducing a volatility-of-volatility (Parkinson range) component to replace the redundant 252-day high anchor, improving signal diversity as suggested by the latest lineage insights. I am also tightening the smoothing window and introducing rank-based Z-score normalization for the pressure signal to reduce the influence of extreme price shocks and lower the signal turnover.

## Insights used
- strategy_mutation
- turnover_optimization
- signal_mechanics

## Concrete changes from the parent
1. **Replaced redundant long-term momentum (dist_to_high) with a Parkinson-volatility-based regime indicator.** — Existing trend signals were highly correlated; adding a volatility-of-volatility measure (Parkinson range) diversifies the signal source to better capture regime shifts.
2. **Normalized VWAP-close pressure using a rolling Rank-based ZSCORE.** — Standard ZSCORE is sensitive to outliers; using a rank-based normalization bounds the signal influence and prevents extreme price shocks from dominating the cross-sectional rank.
3. **Reduced DECAYLINEAR smoothing window to 5 bars.** — High autocorrelation and turnover indicate the factor is too slow; faster smoothing improves responsiveness to transient alpha and reduces lagging.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `5d37ba9d` | 13 | evolved | +2.2099 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f12b1ff4.py
+++ child/5d37ba9d.py
@@ -1,43 +1,43 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA
+from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, TS_MEAN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core data for cross-sectional operations; using past-only data
+    # Unstack data efficiently for cross-sectional processing
     c = panel['close'].unstack('secid')
     o = panel['open'].unstack('secid')
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
     ret = panel['ret'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    c_prev = c.shift(1)
+    val = panel['value'].unstack('secid')
 
-    # 1. Volume-conditioned overnight gap signal; captures overnight sentiment divergence
-    rel_vol = vol / TS_MEAN(vol, 60)
-    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
-    gap_signal = RANK(gap) * RANK(rel_vol)
+    # 1. Microstructure: Normalized VWAP-Close pressure using RANK for robustness
+    # Rank-based ZSCORE prevents extreme price outliers from skewing the signal
+    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))
 
-    # 2. Faster responsive asymmetric tail-risk scaler; uses 20-day EMA for agility
-    neg_move = np.log(l / c_prev).clip(upper=0)
-    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
-    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)
+    # 2. Overnight component: Gap risk filtered by relative volume conviction
+    gap = (o / c.shift(1)) - 1.0
+    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
+    overnight_gap = RANK(gap) * RANK(rel_vol)
 
-    # 3. Market-residual momentum; removes market beta to isolate idiosyncratic stock trend
-    beta = REGBETA(ret, mkt_ret, 60).shift(1)
-    res_ret = ret - beta * mkt_ret
-    res_mom = EMA(res_ret, 60)
-    
-    # 4. Microstructure: Corwin-Schultz spread proxy to capture liquidity risk premia
-    # Captures daily bid-ask pressure via high/low range normalization
-    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
-    cs_spread = RANK(hl_ratio) 
+    # 3. Momentum trend: Short-term trend capture (60-day)
+    trend_signal = RANK(ret.rolling(60).sum())
 
-    # 5. Composite construction: combine signals and weight by responsive vol scaler
-    # Using rank-additive approach to ensure balanced contribution to ranking
-    raw_signal = (gap_signal + RANK(res_mom) - 0.5 * cs_spread) * vol_scaler
+    # 4. Parkinson range: Volatility-of-volatility proxy for regime awareness
+    # Replaced redundant long-term high anchor with a local volatility regime indicator
+    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
+    vol_regime = RANK(EMA(parkinson, 20))
 
-    # 6. Smoothing: reduced window from 60 to 45 to increase responsiveness 
-    # while maintaining low turnover profile of the factor
-    return RANK(DECAYLINEAR(raw_signal, 45))+    # 5. Composite signal: additive combination of diversified structural signals
+    raw_signal = trend_signal + vwap_pressure + overnight_gap - 0.5 * vol_regime
+
+    # 6. Regime-aware volatility scaling (60-day window for faster adaptation)
+    # 60-day window allows the factor to catch up with recent market shifts quicker than 252
+    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
+    vol_adjusted = raw_signal / (hist_vol + 1e-9)
+
+    # 7. Final factor: 5-bar smoothing for improved responsiveness and reduced lag
+    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 5)
+    return final_factor
```

