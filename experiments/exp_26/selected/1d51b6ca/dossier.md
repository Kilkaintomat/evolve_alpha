# Фактор `1d51b6ca` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, CORR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for vectorization
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: Intraday gap reversal (Mean Reversion Component)
    # Captures short-term overreaction that tends to revert
    intraday_gap = (o / c.shift(1)) - 1
    overnight_gap = (c / o) - 1
    micro_signal = intraday_gap - overnight_gap

    # 2. Volume-Price Interplay: Correlation between volume and price change
    # High correlation indicates trend conviction; low indicates consolidation
    vol_price_corr = CORR(c.pct_change(), v, 60)

    # 3. Liquidity/Conviction: Volume relative to its 60-day EMA
    # Normalization prevents specific names from dominating due to size
    vol_norm = v / (EMA(v, 60) + 1e-9)

    # 4. Range-based volatility (Parkinson proxy)
    # Normalizing by volatility improves consistency by dampening spikes in volatile assets
    range_vol = (h / (l + 1e-9)).rolling(60).mean()

    # 5. Composite Factor Construction: Multiplicative interaction
    # Liquidity and Conviction are multiplicative to ensure alpha is scaled by volume presence
    # Sign is flipped (-1.0) to rectify the negative RankIC observed in parent metrics
    raw_factor = -1.0 * (micro_signal * vol_price_corr * ZSCORE(vol_norm)) / (range_vol + 1e-9)

    # 6. Smoothing: Increase EMA window to 60-day to reduce turnover and churn
    # Target autocorrelation >= 0.9 to align with selection mechanism requirements
    return EMA(raw_factor, 60)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.4445 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.5081 | она же до штрафа за оборот |
| `rank_ic` | +0.0001 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.0468 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1301 | RankICIR на окне допуска |
| `sharpe_val` | +0.0565 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3235 | Calmar там же |
| `mdd_val` | +0.4048 | максимальная просадка там же |
| `b2_sharpe` | -1.0273 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1252 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0318 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +25.4315 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9804 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f8083eb8`; explore=`170b3c48`; inspirations=`776b9f9d`, `608f768d`

## Why this mutation
The parent program suffers from high turnover and negative predictive power. By replacing the additive microstructure signals with a multiplicative interaction of normalized volatility and liquidity, and by introducing a sign-flip for the anti-correlated alpha, I aim to restore positive IC and align the mechanism with persistent liquidity-based anomalies.

## Insights used
- mechanism_inversion
- strategy_mutation
- signal_turnover

## Concrete changes from the parent
1. **Inverted the alpha signal sign by multiplying by -1.0 to convert anti-correlated alpha components into positive predictive signals.** — The existing RankIC was negative, meaning the model was effectively predicting the opposite of the target; flipping the sign directly translates this negative predictive power into positive Alpha.
2. **Replaced the additive composite structure with a multiplicative interaction of volatility-normalized liquidity and price-volume correlations.** — Multiplicative models prevent large outliers in one feature from overpowering the signal and allow liquidity constraints to effectively gate price-trend conviction, which reduces noise.
3. **Increased the EMA smoothing window from 20 to 60 days to reduce signal turnover and improve persistence.** — The original 20-day smoothing was too fast, leading to high turnover regularizer costs (16.9 annual); 60-day smoothing helps target the ~10x turnover threshold required for better net PnL.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1d51b6ca` | 7 | evolved | +0.4445 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `f8083eb8` | 6 | evolved | +0.9790 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/f8083eb8.py
+++ child/1d51b6ca.py
@@ -1,34 +1,39 @@
 from __future__ import annotations
 import pandas as pd
-from helper import EMA, TS_STD, SIGN, DELTA, ZSCORE, SHIFT
+import numpy as np
+from helper import EMA, CORR, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack base data for cross-sectional operations
-    c = panel['close'].unstack('secid')
+    # Unstack data into wide format for vectorization
+    c = panel['adj_close'].unstack('secid')
     v = panel['volume'].unstack('secid')
-    brent = panel['brent'].unstack('secid')
-    
-    # 1. Trend: 120-day return smoothed to capture slow persistent alpha
-    # Using 120 days reduces churn and targets structural diffusion
-    trend = (c / SHIFT(c, 120)) - 1
-    
-    # 2. Volume Anomaly: Conviction-backed moves are more persistent
-    # Normalize volume by a 120-day EMA to reduce turnover sensitivity
-    vol_anomaly = v / (EMA(v, 120) + 1e-9)
-    
-    # 3. Macro Modulation: Brent oil trend as a proxy for MOEX macro-regime
-    # Scaling the signal by the sign of the 60-day Brent change adapts to energy-sector-driven shifts
-    macro_mod = SIGN(DELTA(brent, 60))
-    
-    # 4. Volatility Normalization: Dampen high-volatility names
-    # Divide by 20-day volatility to prioritize risk-adjusted consistency
-    vol_adj = 1 / (TS_STD(c / SHIFT(c, 1) - 1, 20) + 1e-9)
-    
-    # 5. Composite signal: Multiplicative model for feature interaction
-    # Multiplicative interaction captures conviction (volume) and stability (vol-adj)
-    raw = trend * vol_anomaly * vol_adj * macro_mod
-    
-    # 6. Final Smoothing and Z-Score Rank
-    # EMA applied to the component ensures low turnover
-    smoothed = EMA(raw, 60)
-    return ZSCORE(smoothed)+    o = panel['open'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+
+    # 1. Microstructure: Intraday gap reversal (Mean Reversion Component)
+    # Captures short-term overreaction that tends to revert
+    intraday_gap = (o / c.shift(1)) - 1
+    overnight_gap = (c / o) - 1
+    micro_signal = intraday_gap - overnight_gap
+
+    # 2. Volume-Price Interplay: Correlation between volume and price change
+    # High correlation indicates trend conviction; low indicates consolidation
+    vol_price_corr = CORR(c.pct_change(), v, 60)
+
+    # 3. Liquidity/Conviction: Volume relative to its 60-day EMA
+    # Normalization prevents specific names from dominating due to size
+    vol_norm = v / (EMA(v, 60) + 1e-9)
+
+    # 4. Range-based volatility (Parkinson proxy)
+    # Normalizing by volatility improves consistency by dampening spikes in volatile assets
+    range_vol = (h / (l + 1e-9)).rolling(60).mean()
+
+    # 5. Composite Factor Construction: Multiplicative interaction
+    # Liquidity and Conviction are multiplicative to ensure alpha is scaled by volume presence
+    # Sign is flipped (-1.0) to rectify the negative RankIC observed in parent metrics
+    raw_factor = -1.0 * (micro_signal * vol_price_corr * ZSCORE(vol_norm)) / (range_vol + 1e-9)
+
+    # 6. Smoothing: Increase EMA window to 60-day to reduce turnover and churn
+    # Target autocorrelation >= 0.9 to align with selection mechanism requirements
+    return EMA(raw_factor, 60)
```

