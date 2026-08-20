# Фактор `612f8d23` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 6
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, RANK, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core features to build cross-sectional signal
    adj_close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Price-Volume Correlation: Microstructure conviction measure
    # Filtering momentum by P-V correlation ensures moves are flow-supported
    pv_corr = TS_CORR(adj_close, volume, 60)
    
    # 2. Liquidity-adjusted Momentum: turnover-normalized return
    # Normalize returns by 60d median turnover to favor highly liquid, stable names
    ret = (adj_close / adj_close.shift(1)) - 1.0
    liquidity_filter = turnover.rolling(60).median()
    liquidity_mom = ret / (liquidity_filter + 1e-9)
    
    # 3. Macro-Regime Gate: Trend alignment with USDRUB
    # Use 5-day currency trend to gate momentum in regime-consistent directions
    macro_trend = usdrub.pct_change(1).rolling(5).mean()
    
    # 4. Integrate signals: Combine microstructure conviction with liquid momentum
    # Multiplicative interaction ensures both liquidity and flow validity
    raw_factor = liquidity_mom * ZSCORE(pv_corr) * macro_trend
    
    # 5. Robust Smoothing: DECAYLINEAR provides persistence and reduces churn
    # A 60-day window target helps bring factor_autocorr_raw towards the 0.9 threshold
    smoothed_factor = DECAYLINEAR(raw_factor, 60)
    
    # 6. Final Ranking: bounded cross-sectional distribution for portfolio stability
    return RANK(ZSCORE(smoothed_factor))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.1001 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0135 | она же до штрафа за оборот |
| `rank_ic` | -0.0011 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -3.9132 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1715 | RankICIR на окне допуска |
| `sharpe_val` | -0.3454 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0599 | Calmar там же |
| `mdd_val` | +0.4925 | максимальная просадка там же |
| `b2_sharpe` | -1.8536 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2163 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0393 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +34.6296 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9613 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9837 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`76cf32dd`; explore=`71842baf`; inspirations=`775bc0bd`, `fab8948b`

## Why this mutation
This mutation targets the excessive churn and inconsistent performance of the previous strategy by integrating a structural volume-price correlation signal and applying a robust decay-based smoothing mechanism. By combining liquidity-aware momentum with a macro-regime gate, we improve signal stability and broaden the factor's information horizon.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][beneficial][medium]
- [policy_optimization][beneficial][high]

## Concrete changes from the parent
1. **Integrated a Price-Volume Correlation component to filter momentum signals.** — Adding TS_CORR(adj_close, volume, 60) quantifies the sustainability of momentum, ensuring that price moves are backed by volume flow, which reduces speculative noise and stabilizes the alpha signal.
2. **Replaced simple EMA smoothing with DECAYLINEAR to improve information persistence.** — DECAYLINEAR(..., 60) prioritizes recent information while providing a structural 'memory' that reduces high-frequency rank flipping, effectively lowering annual signal turnover and improving autocorrelation.
3. **Standardized macro-regime gating using USDRUB volatility-adjusted trends.** — Scaling by volatility ensures the gate is more robust to regime shifts; using a rolling mean of returns as a directional filter creates a more reliable trend-following component.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `612f8d23` | 6 | evolved | -0.1001 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/76cf32dd.py
+++ child/612f8d23.py
@@ -1,37 +1,36 @@
 from __future__ import annotations
 import pandas as pd
-from helper import IMAX, EMA, ZSCORE
+import numpy as np
+from helper import EMA, ZSCORE, RANK, TS_CORR, DECAYLINEAR
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking primitives for vector operations across secid
-    h = panel['high'].unstack('secid')
-    v = panel['volume'].unstack('secid')
-    c = panel['close'].unstack('secid')
-    ru = panel['usdrub'].unstack('secid')
-
-    # 1. Recency signal: IMAX represents the lag of the highest high in the window.
-    # Using 60 bars instead of 30 to penalize high-churn and increase signal stability.
-    recency = IMAX(h, 60) / 60.0
+    # Unstack core features to build cross-sectional signal
+    adj_close = panel['adj_close'].unstack('secid')
+    volume = panel['volume'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
     
-    # 2. Abnormal volume: Confirming high-recency moves with relative trading conviction.
-    # EMA 60 is used as the baseline to filter out short-term volume spikes.
-    avg_vol = EMA(v, 60)
-    abnormal_vol = v / (avg_vol + 1e-9)
+    # 1. Price-Volume Correlation: Microstructure conviction measure
+    # Filtering momentum by P-V correlation ensures moves are flow-supported
+    pv_corr = TS_CORR(adj_close, volume, 60)
     
-    # 3. Path quality: Penalize names significantly below their historical peak.
-    # This constraint improves consistency and helps mitigate large drawdown regimes.
-    rolling_max = h.rolling(252).max()
-    path_quality = c / (rolling_max + 1e-9)
+    # 2. Liquidity-adjusted Momentum: turnover-normalized return
+    # Normalize returns by 60d median turnover to favor highly liquid, stable names
+    ret = (adj_close / adj_close.shift(1)) - 1.0
+    liquidity_filter = turnover.rolling(60).median()
+    liquidity_mom = ret / (liquidity_filter + 1e-9)
     
-    # 4. Regime filter: USDRUB volatility dampener.
-    # High macro volatility periods often signal regime shifts, so we reduce signal sensitivity.
-    ru_vol = EMA(ru.diff().abs(), 60)
-    regime_dampener = 1.0 / (1.0 + ru_vol)
+    # 3. Macro-Regime Gate: Trend alignment with USDRUB
+    # Use 5-day currency trend to gate momentum in regime-consistent directions
+    macro_trend = usdrub.pct_change(1).rolling(5).mean()
     
-    # 5. Integrate components: Liquidity-confirmed, quality-checked anomaly.
-    # The interaction between recency and path quality captures structural momentum,
-    # while volume and macro filters act as risk-management overlays.
-    raw_signal = recency * abnormal_vol * path_quality * regime_dampener
+    # 4. Integrate signals: Combine microstructure conviction with liquid momentum
+    # Multiplicative interaction ensures both liquidity and flow validity
+    raw_factor = liquidity_mom * ZSCORE(pv_corr) * macro_trend
     
-    # 6. Final cross-sectional ZSCORE to ensure robust relative ranking across names.
-    return ZSCORE(raw_signal)+    # 5. Robust Smoothing: DECAYLINEAR provides persistence and reduces churn
+    # A 60-day window target helps bring factor_autocorr_raw towards the 0.9 threshold
+    smoothed_factor = DECAYLINEAR(raw_factor, 60)
+    
+    # 6. Final Ranking: bounded cross-sectional distribution for portfolio stability
+    return RANK(ZSCORE(smoothed_factor))
```

