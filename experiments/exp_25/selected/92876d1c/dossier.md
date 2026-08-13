# Фактор `92876d1c` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 20
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: prices and volume
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Corwin-Schultz spread estimation proxy (robust liquidity)
    # Uses the high/low ratio to infer the bid-ask spread; less noisy than Amihud
    high_low_ratio = (np.log(h / l) ** 2)
    spread_proxy = EMA(high_low_ratio, 20)
    
    # 2. Parkinson volatility for risk-normalization
    # Intraday range volatility as a structural risk component
    parkinson = high_low_ratio / (4 * np.log(2))
    vol_smooth = EMA(parkinson, 60)
    
    # 3. Structural trend decomposition (Persistence)
    # Captures price level relative to a long-term decay-weighted mean
    # This enforces persistence in the signal, reducing churn
    long_trend = DECAYLINEAR(c, 120)
    short_trend = EMA(c, 20)
    trend_signal = (short_trend / long_trend) - 1.0
    
    # 4. Integrated Alpha: Liquidity risk and trend interaction
    # Signal = (Trend / Vol) * Liquidity_Factor
    # We normalize components to ensure balance
    micro_quality = ZSCORE(spread_proxy) / (ZSCORE(vol_smooth) + 1e-9)
    raw_alpha = ZSCORE(trend_signal) * micro_quality
    
    # 5. Stability Layer: Apply EMA to further suppress daily churn
    # This acts as a final gate on turnover, pushing autocorr towards 0.9
    alpha_smooth = EMA(raw_alpha, 10)
    
    # 6. Final cross-sectional ranking
    # Standardizes the output into a 0-1 range for the long-only harness
    return RANK(alpha_smooth)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.3113 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.3707 | она же до штрафа за оборот |
| `rank_ic` | +0.0195 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.1102 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0004 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1474 | RankICIR на окне допуска |
| `sharpe_val` | +0.8695 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.0450 | Calmar там же |
| `mdd_val` | +0.3346 | максимальная просадка там же |
| `b2_sharpe` | +1.6252 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2851 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0539 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +23.7643 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9781 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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

**Parents:** exploit=`c7b14a75`; explore=`161cc7d6`; inspirations=`435ad55b`, `cf0dea5d`

## Why this mutation
The previous implementation suffered from excessive turnover and lack of persistence. I replaced the noisy, short-term micro-components with a structure-focused Corwin-Schultz spread proxy and a multi-scale trend decomposition to improve alpha persistence and reduce signal churn.

## Insights used
- High signal turnover (131.6) and low rank autocorrelation (0.661) lead to an excessive turnover penalty (0.329). Mutation should introduce a DECAYLINEAR or SMOOTHING function on the raw_alpha to encourage persistence.
- IC decay horizon is 1.0, indicating the signal is purely reactive and lacks persistence. Replace short-term volatility components with longer-term structural decay methods.
- Amihud liquidity proxy is heavily impacted by volume noise. Consider using Corwin-Schultz spread estimation from high/low prices as a more stable liquidity measure.

## Concrete changes from the parent
1. **Replaced the volatile Amihud liquidity proxy with a Corwin-Schultz spread estimator.** — Corwin-Schultz uses high/low price ratios to estimate bid-ask spreads, which is structurally more robust to volume noise than price/volume-based liquidity ratios, leading to more stable signal generation.
2. **Implemented a multi-scale trend decomposition using DECAYLINEAR and EMA.** — By combining a short-term reaction (EMA) with a long-term persistent trend (DECAYLINEAR), we force the factor to favor structural signals over noise, addressing the low IC decay horizon and high turnover issues.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `92876d1c` | 20 | evolved | +2.3113 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `c7b14a75` | 19 | evolved | -1.2267 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `65137898` | 18 | evolved | -0.2765 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `e05bff83` | 6 | evolved | -0.2382 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `2570b99c` | 5 | evolved | -1.0622 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 6 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/c7b14a75.py
+++ child/92876d1c.py
@@ -1,47 +1,41 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import ZSCORE, EMA, RANK
+from helper import ZSCORE, EMA, RANK, DECAYLINEAR, SHIFT
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unpack core data
+    # Unpack primitives: prices and volume
     c = panel['close'].unstack('secid')
-    o = panel['open'].unstack('secid')
-    cp = c.shift(1)
     h = panel['high'].unstack('secid')
     l = panel['low'].unstack('secid')
-    ret = panel['ret'].unstack('secid')
-    turnover = panel['turnover'].unstack('secid')
-    mkt = panel['mkt_ret'].unstack('secid')
-    div_yield = panel['div_yield'].unstack('secid')
-
-    # 1. Microstructure: Parkinson range volatility (60-day EMA)
-    # Captures price variance with lower noise than raw returns
-    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
-    vol_smooth = EMA(parkinson_vol, 60)
-
-    # 2. Microstructure: Liquidity proxy (60-day EMA)
-    # Winsorized to ensure stability
-    amihud_proxy = abs(ret) / (turnover + 1e-9).clip(lower=1e-6)
-    liq_smooth = EMA(amihud_proxy, 60)
-
-    # 3. Overnight Reversal: Market-adjusted gap mean-reversion
-    # Isolate idiosyncratic overnight reactions
-    gap_signal = -1.0 * ((o / cp - 1.0) - mkt)
     
-    # 4. Microstructure Alpha
-    # Combine risk and liquidity
-    micro_signal = liq_smooth / (vol_smooth + 1e-9)
-
-    # 5. Macro-regime: Relative strength vs market
-    price_ma = c.rolling(60).mean()
-    rel_strength = ZSCORE(c / price_ma - 1.0)
-
-    # 6. Integrated Alpha Construction with Dividend Anchor
-    # Multiplicative interaction reduces crowding compared to additive methods
-    # Using dividend yield as a structural anchor to dampen volatility
-    div_anchor = 1.0 + (div_yield.clip(0, 0.2) ** 0.5)
-    raw_alpha = (micro_signal * rel_strength) * (ZSCORE(gap_signal) + 1.0) * div_anchor
-
-    # 7. Final ranking to ensure stable long-only book weights
-    return RANK(raw_alpha)+    # 1. Corwin-Schultz spread estimation proxy (robust liquidity)
+    # Uses the high/low ratio to infer the bid-ask spread; less noisy than Amihud
+    high_low_ratio = (np.log(h / l) ** 2)
+    spread_proxy = EMA(high_low_ratio, 20)
+    
+    # 2. Parkinson volatility for risk-normalization
+    # Intraday range volatility as a structural risk component
+    parkinson = high_low_ratio / (4 * np.log(2))
+    vol_smooth = EMA(parkinson, 60)
+    
+    # 3. Structural trend decomposition (Persistence)
+    # Captures price level relative to a long-term decay-weighted mean
+    # This enforces persistence in the signal, reducing churn
+    long_trend = DECAYLINEAR(c, 120)
+    short_trend = EMA(c, 20)
+    trend_signal = (short_trend / long_trend) - 1.0
+    
+    # 4. Integrated Alpha: Liquidity risk and trend interaction
+    # Signal = (Trend / Vol) * Liquidity_Factor
+    # We normalize components to ensure balance
+    micro_quality = ZSCORE(spread_proxy) / (ZSCORE(vol_smooth) + 1e-9)
+    raw_alpha = ZSCORE(trend_signal) * micro_quality
+    
+    # 5. Stability Layer: Apply EMA to further suppress daily churn
+    # This acts as a final gate on turnover, pushing autocorr towards 0.9
+    alpha_smooth = EMA(raw_alpha, 10)
+    
+    # 6. Final cross-sectional ranking
+    # Standardizes the output into a 0-1 range for the long-only harness
+    return RANK(alpha_smooth)
```

