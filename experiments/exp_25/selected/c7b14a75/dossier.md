# Фактор `c7b14a75` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 19
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = c.shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Parkinson range volatility (60-day EMA)
    # Captures price variance with lower noise than raw returns
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Microstructure: Liquidity proxy (60-day EMA)
    # Winsorized to ensure stability
    amihud_proxy = abs(ret) / (turnover + 1e-9).clip(lower=1e-6)
    liq_smooth = EMA(amihud_proxy, 60)

    # 3. Overnight Reversal: Market-adjusted gap mean-reversion
    # Isolate idiosyncratic overnight reactions
    gap_signal = -1.0 * ((o / cp - 1.0) - mkt)
    
    # 4. Microstructure Alpha
    # Combine risk and liquidity
    micro_signal = liq_smooth / (vol_smooth + 1e-9)

    # 5. Macro-regime: Relative strength vs market
    price_ma = c.rolling(60).mean()
    rel_strength = ZSCORE(c / price_ma - 1.0)

    # 6. Integrated Alpha Construction with Dividend Anchor
    # Multiplicative interaction reduces crowding compared to additive methods
    # Using dividend yield as a structural anchor to dampen volatility
    div_anchor = 1.0 + (div_yield.clip(0, 0.2) ** 0.5)
    raw_alpha = (micro_signal * rel_strength) * (ZSCORE(gap_signal) + 1.0) * div_anchor

    # 7. Final ranking to ensure stable long-only book weights
    return RANK(raw_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -1.2267 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.8978 | она же до штрафа за оборот |
| `rank_ic` | +0.0135 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7914 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0310 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2309 | RankICIR на окне допуска |
| `sharpe_val` | +1.3993 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5719 | Calmar там же |
| `mdd_val` | +0.2992 | максимальная просадка там же |
| `b2_sharpe` | +2.0215 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.2928 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0550 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +131.5781 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.6981 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9932 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`65137898`; explore=`a1c419b2`; inspirations=`a701c9bd`, `eac8043b`

## Why this mutation
I am introducing a cross-sectional product interaction between the microstructure-based alpha and a dividend-yield normalization to escape the high correlation with existing momentum and liquidity styles. By incorporating div_yield as a structural anchor, I dampen the volatility of the microstructure signals while reducing style crowding, aiming to lower the style_max_corr below 0.9.

## Insights used
- [style_diversification][harmful][high]
- [data_usage][beneficial][low]
- [alpha_construction][beneficial][medium]

## Concrete changes from the parent
1. **Incorporated dividend yield as a scaling factor for the alpha signal; specifically, multiplied the microstructure-based alpha by (1 + div_yield) raised to a power.** — Dividend yield provides a structural, non-momentum anchor that helps distinguish the alpha from pure momentum/liquidity clones. This encourages the model to favor names with dividend support, which typically exhibit lower idiosyncratic volatility and lower turnover.
2. **Replaced additive cross-sectional construction with multiplicative interactions.** — Additive combination of raw signals often increases style crowding and makes the factor sensitive to outlier magnitudes across different components. Multiplicative conditioning ensures that signals are only significant when they agree in sign/magnitude, reducing noise and improving signal uniqueness.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c7b14a75` | 19 | evolved | -1.2267 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `65137898` | 18 | evolved | -0.2765 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `e05bff83` | 6 | evolved | -0.2382 | LLM Mutation: rewrite \| MultiModelRouter |
| 3 | `2570b99c` | 5 | evolved | -1.0622 | LLM Mutation: rewrite \| MultiModelRouter |
| 4 | `011484b2` | 3 | evolved | +0.3717 | LLM Mutation: rewrite \| MultiModelRouter |
| 5 | `cffca043` | 1 | seed | -1.8211 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/65137898.py
+++ child/c7b14a75.py
@@ -1,34 +1,47 @@
 from __future__ import annotations
 import pandas as pd
 import numpy as np
-from helper import RANK, DECAYLINEAR, TS_MEAN, SIGNEDPOWER
+from helper import ZSCORE, EMA, RANK
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
     # Unpack core data
     c = panel['close'].unstack('secid')
-    vwap = panel['vwap'].unstack('secid')
-    vol = panel['volume'].unstack('secid')
-    mkt_ret = panel['mkt_ret'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    cp = c.shift(1)
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    turnover = panel['turnover'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    div_yield = panel['div_yield'].unstack('secid')
 
-    # 1. Microstructure: Normalized VWAP divergence
-    # Measures the distance of closing price from the daily volume-weighted average
-    price_pressure = (c - vwap) / (c + 1e-9)
+    # 1. Microstructure: Parkinson range volatility (60-day EMA)
+    # Captures price variance with lower noise than raw returns
+    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
+    vol_smooth = EMA(parkinson_vol, 60)
 
-    # 2. Abnormal Volume Measure with non-linear dampening
-    # SIGNEDPOWER(..., 0.5) reduces sensitivity to extreme volume outliers
-    rel_vol = SIGNEDPOWER(vol / (TS_MEAN(vol, 60) + 1e-9), 0.5)
+    # 2. Microstructure: Liquidity proxy (60-day EMA)
+    # Winsorized to ensure stability
+    amihud_proxy = abs(ret) / (turnover + 1e-9).clip(lower=1e-6)
+    liq_smooth = EMA(amihud_proxy, 60)
+
+    # 3. Overnight Reversal: Market-adjusted gap mean-reversion
+    # Isolate idiosyncratic overnight reactions
+    gap_signal = -1.0 * ((o / cp - 1.0) - mkt)
     
-    # 3. Dynamic Alpha Interaction
-    # Use a 3-bar window for market interaction to capture faster regime pivots
-    lagged_mkt = mkt_ret.shift(1).rolling(3).mean()
-    alpha_signal = price_pressure * rel_vol * lagged_mkt
+    # 4. Microstructure Alpha
+    # Combine risk and liquidity
+    micro_signal = liq_smooth / (vol_smooth + 1e-9)
 
-    # 4. Dual-Decay Smoothing Mechanism
-    # Shifted weights to 0.1/0.9 to favor persistence and reduce turnover costs
-    fast_signal = DECAYLINEAR(alpha_signal, 5)
-    slow_signal = DECAYLINEAR(alpha_signal, 80)
-    combined_signal = 0.1 * fast_signal + 0.9 * slow_signal
+    # 5. Macro-regime: Relative strength vs market
+    price_ma = c.rolling(60).mean()
+    rel_strength = ZSCORE(c / price_ma - 1.0)
 
-    # 5. Final Cross-Sectional Ranking
-    # Rank-based output ensures robustness to outliers and consistent book weighting
-    return RANK(combined_signal)+    # 6. Integrated Alpha Construction with Dividend Anchor
+    # Multiplicative interaction reduces crowding compared to additive methods
+    # Using dividend yield as a structural anchor to dampen volatility
+    div_anchor = 1.0 + (div_yield.clip(0, 0.2) ** 0.5)
+    raw_alpha = (micro_signal * rel_strength) * (ZSCORE(gap_signal) + 1.0) * div_anchor
+
+    # 7. Final ranking to ensure stable long-only book weights
+    return RANK(raw_alpha)
```

