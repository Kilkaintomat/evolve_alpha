# Фактор `0cf3ec03` — эксперимент exp_27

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
    # Extract primary signals using adjusted close for return-based metrics
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    fx_ret = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Alpha: VWAP deviation smoothed over 60 days to reduce churn
    # Using DECAYLINEAR to improve persistence and decrease turnover signature
    vwap_dev = DECAYLINEAR(c / vw - 1, 60)

    # 2. Residualization: Remove market beta estimated on 60 bars for dynamic regime-alignment
    # Using a shorter window than 250 to capture regime-specific beta shifts more dynamically
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    residual_alpha = vwap_dev - beta * mkt_ret

    # 3. Regime Filter: Condition signal on FX trend behavior using SIGN switch
    # This forces the signal to amplify directionality only when FX trend persists
    fx_trend = DECAYLINEAR(fx_ret, 60)
    combined_signal = residual_alpha * SIGN(fx_trend)

    # 4. Final smoothing to reduce signal autocorrelation and align with trading costs
    # A 5-day EMA ensures persistence for the T+1 execution lag
    smoothed_factor = EMA(combined_signal, 5)

    # 5. Normalization: SCALE and ZSCORE to ensure cross-sectional cross-consistency
    return SCALE(ZSCORE(smoothed_factor))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.6848 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.4703 | она же до штрафа за оборот |
| `rank_ic` | +0.0252 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.6509 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1604 | RankICIR на окне допуска |
| `sharpe_val` | -0.0183 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.2803 | Calmar там же |
| `mdd_val` | +0.3939 | максимальная просадка там же |
| `b2_sharpe` | -1.2920 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.2038 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0563 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +85.8113 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8826 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`60ec458c`; explore=`5fc6066c`; inspirations=`def4d358`, `8db5df81`

## Why this mutation
I addressed the high signal turnover bottleneck by replacing short-window decay logic with longer-term 60-bar windows and introduced a regime-conditioned switch using the sign of FX trends rather than direct multiplication. This hybrid approach preserves the effective market-residualization mechanism while improving signal stability and reducing turnover costs.

## Insights used
- strategy_mutation: High signal turnover (185.9) incurs a significant penalty (0.465). Use longer decay windows in DECAYLINEAR (e.g., 60-120) to smooth the VWAP deviation and stabilize the factor ranking.
- mechanism_design: The FX trend interaction (residual_alpha * fx_trend) is noisy. Replace with a regime-conditioned switch using SIGN(fx_trend) to amplify signal directionality only when FX momentum is strong.
- turnover_regularization: Factor autocorr (0.444) indicates high frequency volatility. Introduce a 5-day EMA over the final combined signal to reduce churn and align with the 3bp trading cost structure.

## Concrete changes from the parent
1. **Increased the smoothing window for price-volume anomaly detection by shifting from 20-bar to 60-bar DECAYLINEAR windows.** — Short windows contribute to excessive churning in liquid assets. Expanding the window reduces signal noise and lowers annual turnover, directly addressing the turnover regularizer penalty.
2. **Replaced direct multiplicative interaction between macro trends and alpha with a directional signal switch using the SIGN function.** — Direct multiplication by noisy trend signals often amplifies noise during regime transitions. Using the SIGN function acts as a binary regime filter that preserves the sign of the alpha only when the macro condition is active.
3. **Introduced a 5-day EMA post-processing layer on the final composite factor.** — This acts as a low-pass filter to dampen intraday or short-term volatility in the cross-sectional ranking, improving the stability of the signal for the constrained long-short book.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `0cf3ec03` | 4 | evolved | -4.6848 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/60ec458c.py
+++ child/0cf3ec03.py
@@ -1,33 +1,32 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, DECAYLINEAR
+from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstacking data for cross-sectional operations; using adjusted close for returns
-    close = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    volume = panel['volume'].unstack('secid')
-    usdrub = panel['usdrub'].unstack('secid')
-    
-    # 1. VWAP pressure: measures mean reversion of price relative to vwap; 
-    # Use 21-day window to capture intermediate-term liquidity imbalances
-    vwap_pressure = (close / vwap) - 1
-    
-    # 2. Abnormal volume: ratio of current volume to 60-day EMA to identify sentiment intensity;
-    # Helps filter signals by confirming price action with liquidity levels
-    vol_norm = volume / EMA(volume, 60)
-    
-    # 3. Macro regime conditioning: align signal with USDRUB trend to improve market-neutral performance;
-    # Using a 60-day window for stability in macro signals
-    macro_trend = EMA(usdrub.pct_change(20), 60)
-    
-    # 4. Constructing factor base: interaction of liquidity-weighted pressure and macro context.
-    # Using DECAYLINEAR to give more weight to recent observations while maintaining a longer memory
-    # than the original 3-day sum, reducing churn.
-    alpha_base = DECAYLINEAR(vwap_pressure * vol_norm, 21)
-    
-    # 5. Apply macro-multiplier and rank across the cross-section to output target factor values
-    # Ensuring the output is centered and scaled by ranking for robustness.
-    factor = RANK(alpha_base) * RANK(macro_trend)
-    
-    return factor+    # Extract primary signals using adjusted close for return-based metrics
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    fx_ret = panel['usdrub'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. Microstructure Alpha: VWAP deviation smoothed over 60 days to reduce churn
+    # Using DECAYLINEAR to improve persistence and decrease turnover signature
+    vwap_dev = DECAYLINEAR(c / vw - 1, 60)
+
+    # 2. Residualization: Remove market beta estimated on 60 bars for dynamic regime-alignment
+    # Using a shorter window than 250 to capture regime-specific beta shifts more dynamically
+    beta = REGBETA(ret, mkt_ret, 60).shift(1)
+    residual_alpha = vwap_dev - beta * mkt_ret
+
+    # 3. Regime Filter: Condition signal on FX trend behavior using SIGN switch
+    # This forces the signal to amplify directionality only when FX trend persists
+    fx_trend = DECAYLINEAR(fx_ret, 60)
+    combined_signal = residual_alpha * SIGN(fx_trend)
+
+    # 4. Final smoothing to reduce signal autocorrelation and align with trading costs
+    # A 5-day EMA ensures persistence for the T+1 execution lag
+    smoothed_factor = EMA(combined_signal, 5)
+
+    # 5. Normalization: SCALE and ZSCORE to ensure cross-sectional cross-consistency
+    return SCALE(ZSCORE(smoothed_factor))
```

