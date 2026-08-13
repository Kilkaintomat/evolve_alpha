# Фактор `2e7c943f` — эксперимент exp_24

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
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs for cross-sectional processing
    # Using adj_close for return calculations and open/close for gap signals.
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['volume'].unstack('secid')
    # Using volume / shares outstanding (turnover ratio) for liquidity normalization
    turnover_ratio = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Faster Beta-Neutralization (63-day window)
    # Shorter window captures dynamic regime shifts in market sensitivity.
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-Adjusted Momentum
    # Using relative turnover ratio instead of raw value for better scaling.
    amihud_score = idiosyncratic_ret / (turnover_ratio + 1e-9)

    # 3. Overnight Information Component
    # Captures gap-based alpha that momentum signals often ignore.
    gap = np.log(o / (prev_c + 1e-9))

    # 4. Hybrid Alpha Construction
    # Combine the residual momentum with the overnight gap signal.
    # Using decaylinear to ensure recent information dominates.
    combined = DECAYLINEAR(amihud_score + 0.5 * gap, 60)

    # 5. Final Ranking
    # Transform into cross-sectional ranks for long-only book participation.
    return RANK(combined)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.9610 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.0785 | она же до штрафа за оборот |
| `rank_ic` | +0.0237 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.7724 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0003 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2289 | RankICIR на окне допуска |
| `sharpe_val` | +1.1622 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.5520 | Calmar там же |
| `mdd_val` | +0.2598 | максимальная просадка там же |
| `b2_sharpe` | +2.1181 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3101 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0945 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +47.0078 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9698 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9872 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`619733cd`; explore=`2f23d608`; inspirations=`d47af0b4`, `1628c358`

## Why this mutation
The parent factor's reliance on a long 252-day beta window and high autocorrelation (0.968) makes it unresponsive to recent market shifts. By introducing a 63-day beta estimation window for sharper neutralization and incorporating an overnight gap signal as a fast-information component, the factor will balance structural persistence with better reactivity.

## Insights used
- The factor relies on Amihud-based momentum (idiosyncratic_ret/value). High factor_autocorr_raw (0.968) and turnover suggest the signal is too slow.
- The beta estimation window (252) is long. While stable, it might lag regime shifts. Test shorter windows (63/126) for REGBETA to capture more dynamic beta-neutralization in the current market regime.
- Little evidence of overnight/intraday alpha. The raw price input could be decomposed into (open-close(t-1)) and (close-open) to measure gap persistence versus intraday reversal, reducing reliance on slow momentum.

## Concrete changes from the parent
1. **Reduced the beta estimation window from 252 to 63 days and incorporated an overnight gap signal (open/close).** — Shortening the beta window improves sensitivity to current idiosyncratic correlations, while the overnight gap signal captures fast-information diffusion that the original long-decay momentum factor missed.
2. **Replaced the fixed 'value' denominator with a daily turnover ratio (volume / shares outstanding).** — Volume/shares outstanding (turnover_ratio) is a more robust, cross-sectionally comparable measure of liquidity than raw ruble turnover, which scales with price and market cap.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `2e7c943f` | 19 | evolved | +2.9610 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `619733cd` | 4 | evolved | +3.0075 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/619733cd.py
+++ child/2e7c943f.py
@@ -1,37 +1,38 @@
 from __future__ import annotations
 import pandas as pd
-from helper import RANK, EMA, DECAYLINEAR, REGBETA, SIGNEDPOWER, TS_STD
+import numpy as np
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack core inputs to wide format for cross-sectional operations;
-    # adj_close is preferred for return calculations.
-    c = panel['close'].unstack('secid')
-    v = panel['value'].unstack('secid')
+    # Unstack inputs for cross-sectional processing
+    # Using adj_close for return calculations and open/close for gap signals.
+    c = panel['adj_close'].unstack('secid')
+    o = panel['open'].unstack('secid')
+    prev_c = c.shift(1)
+    v = panel['volume'].unstack('secid')
+    # Using volume / shares outstanding (turnover ratio) for liquidity normalization
+    turnover_ratio = panel['turnover'].unstack('secid')
     ret = panel['ret'].unstack('secid')
     mkt_ret = panel['mkt_ret'].unstack('secid')
-    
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
-    return EMA(ranked, 250)+
+    # 1. Faster Beta-Neutralization (63-day window)
+    # Shorter window captures dynamic regime shifts in market sensitivity.
+    beta = REGBETA(ret, mkt_ret, 63)
+    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
+
+    # 2. Liquidity-Adjusted Momentum
+    # Using relative turnover ratio instead of raw value for better scaling.
+    amihud_score = idiosyncratic_ret / (turnover_ratio + 1e-9)
+
+    # 3. Overnight Information Component
+    # Captures gap-based alpha that momentum signals often ignore.
+    gap = np.log(o / (prev_c + 1e-9))
+
+    # 4. Hybrid Alpha Construction
+    # Combine the residual momentum with the overnight gap signal.
+    # Using decaylinear to ensure recent information dominates.
+    combined = DECAYLINEAR(amihud_score + 0.5 * gap, 60)
+
+    # 5. Final Ranking
+    # Transform into cross-sectional ranks for long-only book participation.
+    return RANK(combined)
```

