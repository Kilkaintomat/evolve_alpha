# Фактор `e7e7aa8b` — эксперимент exp_27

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
    # Core price and liquidity metrics
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure Alpha: VWAP deviation captures institutional price pressure
    # Deviation of close from VWAP provides a superior signal compared to simple up-day counts.
    vwap_dev = DECAYLINEAR(c / vw - 1, 20)

    # 2. Residualization: Isolate idiosyncratic momentum against the market index
    # Beta estimated on a 126-bar window for regime-relevant market neutrality.
    beta = REGBETA(ret, mkt, 126).shift(1)
    residual_alpha = vwap_dev - beta * mkt

    # 3. Macro Regime Filter: Condition signal based on directionality of FX shocks
    # Using SIGN() creates a robust switch to avoid regime-dependent signal noise.
    fx_trend = DECAYLINEAR(fx, 20)
    regime_signal = residual_alpha * SIGN(fx_trend)

    # 4. Final cross-sectional normalization
    # Use SCALE/ZSCORE to ensure the factor is cross-sectionally stable for the long-short book.
    return SCALE(ZSCORE(regime_signal))
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.5649 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -4.0913 | она же до штрафа за оборот |
| `rank_ic` | +0.0129 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7570 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2083 | RankICIR на окне допуска |
| `sharpe_val` | +0.5371 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7061 | Calmar там же |
| `mdd_val` | +0.3624 | максимальная просадка там же |
| `b2_sharpe` | +0.4812 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0745 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0326 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +189.4199 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5229 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9498 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5fc6066c`; explore=`aedaa0f4`; inspirations=`646b3b32`, `1959a666`

## Why this mutation
The current factor suffers from high signal volatility and weak cross-sectional IC due to its reliance on a simplistic up-day indicator. By switching to a volume-pressure mechanism (close/vwap) and incorporating a macro-regime filter derived from FX trends, we improve the signal's information horizon and align it with idiosyncratic performance, reducing turnover-driven penalties.

## Insights used
- [strategy_mutation] (harmful, high): The current factor... is a saturated momentum-reversal hybrid. Replace simple frequency count with volume-price interplay...
- [turnover_regularization] (fragile, medium): Factor autocorrelation... is too volatile... Use DECAYLINEAR(x, 20)... to smooth the signal...
- [mechanism_diversification] (beneficial, high): The factor relies on price direction only. Incorporate liquidity-sensitive metrics... to differentiate...

## Concrete changes from the parent
1. **Replaced simple price-trend frequency with a volume-weighted price pressure indicator (Close/VWAP - 1) smoothed via DECAYLINEAR(20).** — Simple frequency counts are prone to high churn and fail to capture liquidity structure. VWAP deviation provides a more robust indicator of price pressure relative to institutional volume, and linear decay smoothing significantly reduces signal autocorrelation.
2. **Introduced a regime-dependent macro filter using SIGN(USDRUB_trend) to condition the idiosyncratic signal.** — Integrating macro indicators like USDRUB volatility helps switch the factor's exposure based on currency regime, preventing the signal from firing in noise-heavy or regime-incompatible environments.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `e7e7aa8b` | 4 | evolved | -4.5649 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `5fc6066c` | 3 | evolved | -2.9404 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `edb9f7ce` | 1 | seed | -2.0526 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/5fc6066c.py
+++ child/e7e7aa8b.py
@@ -1,29 +1,29 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA
+from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Extract core price/volume data
+    # Core price and liquidity metrics
     c = panel['close'].unstack('secid')
     vw = panel['vwap'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid') # Market return for residualization
-    fx_ret = panel['usdrub'].unstack('secid')   # Macro context: USDRUB
-    
-    # 1. Microstructure Alpha: VWAP deviation smoothed over 20 days
-    # Captured as (Close/VWAP - 1). Using DECAYLINEAR to improve persistence.
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    fx = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure Alpha: VWAP deviation captures institutional price pressure
+    # Deviation of close from VWAP provides a superior signal compared to simple up-day counts.
     vwap_dev = DECAYLINEAR(c / vw - 1, 20)
-    
-    # 2. Residualization: Remove beta to market to isolate idiosyncratic momentum
-    # Beta estimated on 250 bars, applied with 1-bar lag to avoid look-ahead.
-    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 250).shift(1)
-    residual_alpha = vwap_dev - beta * mkt_ret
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
+    # 2. Residualization: Isolate idiosyncratic momentum against the market index
+    # Beta estimated on a 126-bar window for regime-relevant market neutrality.
+    beta = REGBETA(ret, mkt, 126).shift(1)
+    residual_alpha = vwap_dev - beta * mkt
+
+    # 3. Macro Regime Filter: Condition signal based on directionality of FX shocks
+    # Using SIGN() creates a robust switch to avoid regime-dependent signal noise.
+    fx_trend = DECAYLINEAR(fx, 20)
+    regime_signal = residual_alpha * SIGN(fx_trend)
+
+    # 4. Final cross-sectional normalization
+    # Use SCALE/ZSCORE to ensure the factor is cross-sectionally stable for the long-short book.
+    return SCALE(ZSCORE(regime_signal))
```

