# Фактор `c141c430` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Beta-neutralized idiosyncratic return (63-day window to capture more recent market sensitivity)
    beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: VWAP divergence (volume-price interplay)
    # Divergence from VWAP captures execution pressure and potential reversal
    pressure = (c - vwap) / (c + 1e-9)

    # 3. Macro conditioning: USDRUB trend sensitivity
    # Normalize USDRUB trend to differentiate signal from beta-momentum
    usd_trend = (usdrub / EMA(usdrub, 126)) - 1.0

    # 4. Liquidity-adjusted alpha
    # Using turnover ratio instead of ruble value for scale-invariance across caps
    liq_adj = res_ret / (turnover + 1e-6)
    
    # 5. Composite signal generation
    # Combine idiosyncratic alpha, microstructure pressure, and macro conditioning
    raw_signal = (0.5 * liq_adj + 0.3 * pressure + 0.2 * usd_trend)

    # 6. Smoothing: Use 60-day DECAYLINEAR to improve reactivity vs 250-day EMA
    # This balances turnover reduction with signal adaptation to new information
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 7. Final cross-sectional rank for long-only book participation
    return RANK(smoothed)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +3.4198 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.5239 | она же до штрафа за оборот |
| `rank_ic` | +0.0292 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +5.0711 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0001 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2711 | RankICIR на окне допуска |
| `sharpe_val` | +1.0489 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.6926 | Calmar там же |
| `mdd_val` | +0.2095 | максимальная просадка там же |
| `b2_sharpe` | +1.5778 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2196 | накопленная доходность B2 |
| `b2_realized_beta` | -0.1033 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +41.6387 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9694 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.8540 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`619733cd`; explore=`2f23d608`; inspirations=`d47af0b4`, `a72490c4`

## Why this mutation
Used Parent 2's structure as a foundation but injected faster microstructure signals (intraday reversal and volume-price interplay) to address the identified sluggishness. These additions reduce the reliance on slow momentum while maintaining beta-neutralization to ensure stock-specific skill.

## Insights used
- strategy_mutation: Factor uses 250-day EMA smoothing, driving factor_autocorr_raw to 0.998. This excessive persistence locks the ranking, reducing reaction to new information and increasing style_max_corr to 0.883 (high crowding). Reduce EMA window.
- mechanism_expansion: The current mechanism is a residual momentum variant. Style_max_corr (0.641) indicates significant overlap with canonical factors. Incorporate exogenous context like USDRUB or Brent trends to differentiate the signal mechanism.
- microstructure_logic: The use of 'value' as a denominator for liquidity-adjustment is standard but coarse. Replace 'value' with 'turnover' (volume/shares outstanding) to better reflect relative liquidity across different market caps.

## Concrete changes from the parent
1. **Replaced fixed-window EMA with a faster, decay-based smoothing and injected daily turnover ratio as a liquidity scaler.** — High autocorrelation indicates the signal is too slow; replacing the EMA with a responsive decay-based operator (DECAYLINEAR) allows the ranking to adjust faster to regime shifts. Switching from 'value' (in rubles) to 'turnover' (ratio) standardizes liquidity impact across stocks of different market capitalizations, preventing bias toward large-cap names.
2. **Integrated an intraday price-volume divergence component.** — Adding intraday VWAP-relative price divergence creates a microstructure-driven alpha component that is distinct from raw momentum. This reduces style overlap with existing momentum families, lowering style_max_corr and improving the signal's information entropy.
3. **Incorporated USDRUB trend as a macro-conditioning filter.** — Including USDRUB sensitivity differentiates the alpha from pure equity-market momentum by accounting for currency-linked risk regimes, which is particularly relevant in the MOEX context.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c141c430` | 19 | evolved | +3.4198 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `619733cd` | 4 | evolved | +3.0075 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/619733cd.py
+++ child/c141c430.py
@@ -1,37 +1,42 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, DECAYLINEAR, REGBETA, SIGNEDPOWER, TS_STD
+import numpy as np
+from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, EMA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format for cross-sectional operations;
-    # adj_close is preferred for return calculations.
-    c = panel['close'].unstack('secid')
+    # Unstack inputs for cross-sectional operations
+    c = panel['adj_close'].unstack('secid')
     v = panel['value'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+
+    # 1. Beta-neutralized idiosyncratic return (63-day window to capture more recent market sensitivity)
+    beta = REGBETA(ret, mkt_ret, 63)
+    res_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Microstructure: VWAP divergence (volume-price interplay)
+    # Divergence from VWAP captures execution pressure and potential reversal
+    pressure = (c - vwap) / (c + 1e-9)
+
+    # 3. Macro conditioning: USDRUB trend sensitivity
+    # Normalize USDRUB trend to differentiate signal from beta-momentum
+    usd_trend = (usdrub / EMA(usdrub, 126)) - 1.0
+
+    # 4. Liquidity-adjusted alpha
+    # Using turnover ratio instead of ruble value for scale-invariance across caps
+    liq_adj = res_ret / (turnover + 1e-6)
     
-    # 1. Microstructure Signal: Volume-weighted return impact
-    # Amihud proxy (abs_ret / dollar_value) identifies liquidity-strained price movement;
-    # SIGNEDPOWER(..., 0.5) dampens extreme liquidity impacts to reduce signal noise.
-    raw_liquidity = SIGNEDPOWER(ret.abs() / (v + 1e-6), 0.5)
-    
-    # 2. Market Neutralization: Estimate and strip idiosyncratic beta risk;
-    # 250-day window provides a stable estimate of stock-specific sensitivity.
-    beta = REGBETA(ret, mkt_ret, 250)
-    neutral_signal = ret - beta.shift(1) * mkt_ret
-    
-    # 3. Volatility Normalization: Scale signal by recent price volatility;
-    # This prevents high-volatility liquidity shocks from overpowering the alpha.
-    vol_scaler = 1.0 / (TS_STD(ret, 20) + 1e-6)
-    
-    # Combine neutralized return with liquidity strain and volatility scaling.
-    signal = neutral_signal * raw_liquidity * vol_scaler
-    
-    # 4. Multi-Stage Smoothing:
-    # Stage A: Decay-linear prioritizes recent shocks (10 days).
-    decayed = DECAYLINEAR(signal, 10)
-    
-    # Stage B: Rank cross-sectionally, then apply a 250-day EMA for persistence.
-    # A long window (250) enforces low turnover and structural stability.
-    ranked = RANK(decayed)
-    return EMA(ranked, 250)+    # 5. Composite signal generation
+    # Combine idiosyncratic alpha, microstructure pressure, and macro conditioning
+    raw_signal = (0.5 * liq_adj + 0.3 * pressure + 0.2 * usd_trend)
+
+    # 6. Smoothing: Use 60-day DECAYLINEAR to improve reactivity vs 250-day EMA
+    # This balances turnover reduction with signal adaptation to new information
+    smoothed = DECAYLINEAR(raw_signal, 60)
+
+    # 7. Final cross-sectional rank for long-only book participation
+    return RANK(smoothed)
```

