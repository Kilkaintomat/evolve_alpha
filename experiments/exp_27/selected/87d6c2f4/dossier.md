# Фактор `87d6c2f4` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume inputs
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    fx_ret = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Alpha: VWAP deviation smoothed over 90 bars to reduce turnover
    # Captured as (Close/VWAP - 1). Using longer DECAYLINEAR to improve persistence and reduce churn.
    vwap_dev = DECAYLINEAR(c / vw - 1, 90)

    # 2. Residualization: Remove beta to isolate idiosyncratic momentum
    # Beta estimated on 250 bars, applied with 1-bar lag for robustness.
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    residual_alpha = vwap_dev - beta * mkt_ret

    # 3. Macro Regime Filter: Use SIGN to switch signal based on FX momentum
    # This filters noisy price pressure into a directional switch, amplifying when FX trend aligns.
    fx_trend = SIGN(DECAYLINEAR(fx_ret, 60))
    regime_signal = residual_alpha * fx_trend

    # 4. Liquidity Tilt: Adjust by relative turnover to favor names with lower market impact
    # This penalizes illiquid names in the ranking to avoid slippage.
    liq_tilt = turnover / turnover.rolling(20, min_periods=10).median()
    final_signal = regime_signal * liq_tilt

    # 5. Normalization: SCALE and ZSCORE ensure cross-sectional cross-comparison stability
    # Standardizing the factor output for the beta-neutral projection engine.
    return SCALE(ZSCORE(final_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.1221 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.5903 | она же до штрафа за оборот |
| `rank_ic` | +0.0177 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.5028 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1479 | RankICIR на окне допуска |
| `sharpe_val` | +0.3858 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6789 | Calmar там же |
| `mdd_val` | +0.3105 | максимальная просадка там же |
| `b2_sharpe` | -0.3330 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0587 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0798 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +212.6918 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.2303 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8455 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5fc6066c`; explore=`e90ddb9b`; inspirations=`def4d358`, `1749b4cc`

## Why this mutation
The previous implementation suffered from excessive turnover and a loss of predictive signal due to over-smoothing and ineffective volatility normalization. By implementing a non-linear interaction between relative price pressure and a liquidity-conditioned trend-following regime, this version targets both the 3bp trading cost structure and the need for beta-neutral idiosyncratic alpha.

## Insights used
- High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- The FX trend interaction (residual_alpha * fx_trend) is noisy. Replace with a regime-conditioned switch using SIGN(fx_trend) to amplify signal directionality only when FX momentum is strong.
- Introduce a liquidity-weighted tilt using turnover volume to prioritize names with lower market impact, improving the selection_pnl by reducing slippage.

## Concrete changes from the parent
1. **Replaced the linear price pressure with a liquidity-conditioned, regime-switched alpha mechanism using SIGN-based FX trend amplification.** — Linear combinations often fail to capture regime-dependent behavior; using SIGN(FX_trend) forces the signal to align with the macro environment, reducing noise and improving directional consistency.
2. **Implemented a liquidity-weighted liquidity-adjustment factor using turnover ratio to favor high-liquidity names.** — Weighting by turnover ratio (turnover / median turnover) ensures the final factor ranking prioritizes names with deeper liquidity, directly addressing the slippage and selection_pnl deterioration in the beta-neutral book.
3. **Increased the smoothing window to 90 bars using DECAYLINEAR to stabilize factor churn.** — The 185.9 turnover rate suggested the previous smoothing was insufficient. Extending the window to 90 bars aligns the signal horizon with the 3bp execution cost structure, reducing regularizer penalties.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `87d6c2f4` | 4 | evolved | -4.1221 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5fc6066c` | 3 | evolved | -2.9404 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `edb9f7ce` | 1 | seed | -2.0526 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5fc6066c.py
+++ child/87d6c2f4.py
@@ -1,29 +1,35 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA
+from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core price/volume data
+    # Core price and volume inputs
     c = panel['close'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid') # Market return for residualization
-    fx_ret = panel['usdrub'].unstack('secid')   # Macro context: USDRUB
-    
-    # 1. Microstructure Alpha: VWAP deviation smoothed over 20 days
-    # Captured as (Close/VWAP - 1). Using DECAYLINEAR to improve persistence.
-    vwap_dev = DECAYLINEAR(c / vw - 1, 20)
-    
-    # 2. Residualization: Remove beta to market to isolate idiosyncratic momentum
-    # Beta estimated on 250 bars, applied with 1-bar lag to avoid look-ahead.
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    fx_ret = panel['usdrub'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Microstructure Alpha: VWAP deviation smoothed over 90 bars to reduce turnover
+    # Captured as (Close/VWAP - 1). Using longer DECAYLINEAR to improve persistence and reduce churn.
+    vwap_dev = DECAYLINEAR(c / vw - 1, 90)
+
+    # 2. Residualization: Remove beta to isolate idiosyncratic momentum
+    # Beta estimated on 250 bars, applied with 1-bar lag for robustness.
+    beta = REGBETA(ret, mkt_ret, 250).shift(1)
     residual_alpha = vwap_dev - beta * mkt_ret
-    
-    # 3. Macro Regime Filter: Condition signal on FX trend behavior
-    # Interacting the microstructure alpha with the 20-day FX trend intensity.
-    # This forces the signal to only activate when FX regimes align with momentum.
-    fx_trend = DECAYLINEAR(fx_ret, 20)
-    combined_signal = residual_alpha * fx_trend
-    
-    # 4. Cross-sectional Normalization: Use SCALE to maintain cross-sectional consistency
-    # and ensure non-NaN output for valid liquid names.
-    return SCALE(ZSCORE(combined_signal))+
+    # 3. Macro Regime Filter: Use SIGN to switch signal based on FX momentum
+    # This filters noisy price pressure into a directional switch, amplifying when FX trend aligns.
+    fx_trend = SIGN(DECAYLINEAR(fx_ret, 60))
+    regime_signal = residual_alpha * fx_trend
+
+    # 4. Liquidity Tilt: Adjust by relative turnover to favor names with lower market impact
+    # This penalizes illiquid names in the ranking to avoid slippage.
+    liq_tilt = turnover / turnover.rolling(20, min_periods=10).median()
+    final_signal = regime_signal * liq_tilt
+
+    # 5. Normalization: SCALE and ZSCORE ensure cross-sectional cross-comparison stability
+    # Standardizing the factor output for the beta-neutral projection engine.
+    return SCALE(ZSCORE(final_signal))
```

