# Фактор `74ed2cef` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs: price, vwap, market returns, and macro FX trends
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    fx_ret = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure Alpha: VWAP deviation smoothed over 60 days
    # Using a 60-day DECAYLINEAR significantly reduces turnover versus 20-day horizons.
    vwap_dev = DECAYLINEAR(c / vw - 1, 60)
    
    # 2. Residualization: Remove market beta exposure (250-bar estimation)
    # Isolates stock-specific performance to ensure beta-neutral book success.
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
    residual_alpha = vwap_dev - beta * mkt_ret
    
    # 3. Macro Regime Filter: Use sign filter instead of raw trend magnitude
    # This forces the signal to switch orientation only on clear FX momentum shifts.
    fx_regime = SIGN(DECAYLINEAR(fx_ret, 60))
    regime_alpha = residual_alpha * fx_regime
    
    # 4. Final Smoothing: 5-bar EMA to improve stability of final ranks
    # This prevents day-to-day oscillations which reduce Net PnL.
    smoothed_alpha = EMA(regime_alpha, 5)
    
    # 5. Normalization: SCALE/ZSCORE ensures consistent cross-sectional ranking
    # This maps the residualized/macro-filtered signal into a tradeable factor matrix.
    return SCALE(ZSCORE(smoothed_alpha))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -5.8342 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -5.6338 | она же до штрафа за оборот |
| `rank_ic` | +0.0260 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.7810 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1726 | RankICIR на окне допуска |
| `sharpe_val` | +0.1537 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.4406 | Calmar там же |
| `mdd_val` | +0.3503 | максимальная просадка там же |
| `b2_sharpe` | -0.6978 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1229 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0646 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +80.1595 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9046 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`fcaca789`; explore=`5fc6066c`; inspirations=`def4d358`, `8db5df81`

## Why this mutation
This evolution combines the robust mechanism of residualized VWAP deviation from Parent 2 with a stability-focused design to address high signal turnover. By replacing volatile short-term components with a 60-bar EMA and introducing a directional regime switch, we aim to stabilize the factor's ranking and reduce the churn-related penalty.

## Insights used
- High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- The FX trend interaction (residual_alpha * fx_trend) is noisy. Replace with a regime-conditioned switch using SIGN(fx_trend) to amplify signal directionality only when FX momentum is strong.
- Factor autocorr (0.444) indicates high frequency volatility. Introduce a 5-day EMA over the final combined signal to reduce churn and align with the 3bp trading cost structure.

## Concrete changes from the parent
1. **Replaced short-term microstructure signals with a longer 60-bar DECAYLINEAR smoothing of VWAP deviations.** — High churn is the primary fitness killer. Smoothing the alpha at the input level using a longer horizon significantly improves signal persistence (autocorrelation) and reduces turnover costs.
2. **Transformed FX regime interaction into a binary sign-based multiplier (SIGN(fx_trend)).** — Multiplicative interactions can amplify noise in low-trend regimes. A binary switch (directional filter) provides a cleaner binary regime alignment that isolates periods of strong macro coherence.
3. **Added a 5-bar EMA on the final cross-sectional rank output.** — Introduced a terminal smoothing step to further dampen noise spikes, ensuring the factor ranks are more stable day-to-day, which is critical for the 3bp trading cost structure.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `74ed2cef` | 4 | evolved | -5.8342 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/fcaca789.py
+++ child/74ed2cef.py
@@ -1,12 +1,32 @@
-"""GTJA #16: Guotai-Junan Alpha191 factor. Data: v vw."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MAX, TS_CORR
-
+from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    v = panel["volume"].unstack("secid")
-    vw = panel["vwap"].unstack("secid")
-    return -1 * TS_MAX(RANK(TS_CORR(RANK(v), RANK(vw), 5)), 5)+    # Extract core inputs: price, vwap, market returns, and macro FX trends
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    fx_ret = panel['usdrub'].unstack('secid')
+    
+    # 1. Microstructure Alpha: VWAP deviation smoothed over 60 days
+    # Using a 60-day DECAYLINEAR significantly reduces turnover versus 20-day horizons.
+    vwap_dev = DECAYLINEAR(c / vw - 1, 60)
+    
+    # 2. Residualization: Remove market beta exposure (250-bar estimation)
+    # Isolates stock-specific performance to ensure beta-neutral book success.
+    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
+    residual_alpha = vwap_dev - beta * mkt_ret
+    
+    # 3. Macro Regime Filter: Use sign filter instead of raw trend magnitude
+    # This forces the signal to switch orientation only on clear FX momentum shifts.
+    fx_regime = SIGN(DECAYLINEAR(fx_ret, 60))
+    regime_alpha = residual_alpha * fx_regime
+    
+    # 4. Final Smoothing: 5-bar EMA to improve stability of final ranks
+    # This prevents day-to-day oscillations which reduce Net PnL.
+    smoothed_alpha = EMA(regime_alpha, 5)
+    
+    # 5. Normalization: SCALE/ZSCORE ensures consistent cross-sectional ranking
+    # This maps the residualized/macro-filtered signal into a tradeable factor matrix.
+    return SCALE(ZSCORE(smoothed_alpha))
```

