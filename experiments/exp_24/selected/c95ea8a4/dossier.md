# Фактор `c95ea8a4` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 7
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract unstacked data for cross-sectional processing
    curr_c = panel['adj_close'].unstack('secid')
    curr_h = panel['high'].unstack('secid')
    curr_l = panel['low'].unstack('secid')
    curr_v = panel['value'].unstack('secid')
    curr_ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud liquidity proxy for price impact
    # Measures ruble-volume efficiency; higher impact suggests potential for price drift
    amihud = (abs(curr_ret) / (curr_v + 1e-9)).rolling(20).mean()

    # 2. Parkinson volatility normalization to dampen noisy signals during high-dispersion regimes
    # Uses high-low range to estimate daily noise intensity
    parkinson_vol = (np.log(curr_h / curr_l) ** 2).rolling(20).mean()

    # 3. Macro Trend Tilt: 30-day USDRUB change standardized to capture regime drift
    # Provides exposure to macro-regime sensitive alpha
    usd_delta = usdrub.diff(30) / (usdrub.rolling(60).std() + 1e-9)
    macro_tilt = np.tanh(usd_delta)

    # 4. Construct raw alpha as a liquidity-impact anomaly modulated by macro-regime
    # Inverting liquidity impact as high-impact stocks often mean-revert
    raw_alpha = macro_tilt * (RANK(-1.0 * amihud) / (parkinson_vol + 1e-9))

    # 5. Beta-neutralization to remove market-wide exposure
    # We isolate idiosyncratic skill by subtracting beta-projected market return
    beta = REGBETA(raw_alpha, mkt_ret, 60)
    res_alpha = raw_alpha - beta.shift(1) * mkt_ret

    # 6. Smoothing with DECAYLINEAR to optimize turnover and decay horizon
    # A 60-bar window provides robust autocorrelation suitable for long-only books
    final_alpha = DECAYLINEAR(res_alpha, 60)

    # Continuous cross-sectional ranking
    return RANK(final_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9629 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.9899 | она же до штрафа за оборот |
| `rank_ic` | +0.0104 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +3.3073 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2373 | RankICIR на окне допуска |
| `sharpe_val` | +0.4384 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.6336 | Calmar там же |
| `mdd_val` | +0.3618 | максимальная просадка там же |
| `b2_sharpe` | -0.5716 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1310 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0015 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +10.7946 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9939 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.6602 | доля вселенной с непустым значением фактора |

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
**Mutation archetype:** Hybrid

**Parents:** exploit=`29294563`; explore=`3f287cd1`; inspirations=`fadc2323`, `1f41df17`

## Why this mutation
This evolution combines liquidity-based microstructure anomalies with macro-conditioned regime tilts to break style correlation with standard momentum. By introducing a decay-based smoothing and volatility normalization, we aim to improve recency-weighted RankICIR while reducing signal turnover.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_optimization][fragile][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity impact proxy and scaled it by Parkinson volatility to create a microstructure-sensitive signal.** — This replaces complex price-volume interactions with a more direct measure of structural market friction, which is robust to regime shifts and improves signal quality.
2. **Added a continuous USDRUB macro-regime tilt using a scaled trend signal.** — Incorporating exogenous context allows the factor to adapt to FX-driven volatility waves in the MOEX, reducing style correlation and boosting residual alpha.
3. **Applied DECAYLINEAR (60) for signal smoothing to replace rigid hardcoded scalars.** — This reduces signal noise and turnover, directly addressing the high turnover penalty while improving factor autocorrelation.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `c95ea8a4` | 7 | evolved | +0.9629 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `29294563` | 1 | seed | +1.3341 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/29294563.py
+++ child/c95ea8a4.py
@@ -1,17 +1,43 @@
-"""GTJA #55: Guotai-Junan Alpha191 factor. Data: c o h l pc."""
 from __future__ import annotations
-
+import pandas as pd
 import numpy as np
-import pandas as pd
-
-from helper import TS_SUM, SHIFT
-from seed_pools.ops import GREATER
-
+from helper import RANK, DECAYLINEAR, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    o = panel["open"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    l = panel["low"].unstack("secid")
-    pc = c.shift(1)
-    return TS_SUM(16 * (c - pc + (c - o) / 2 + pc - SHIFT(o, 1)) / (np.abs(h - SHIFT(l, 1)) + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(l - pc) > np.abs(h - SHIFT(l, 1))) & (np.abs(l - pc) > np.abs(h - pc))), np.abs(l - pc) + np.abs(h - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4).where(~((np.abs(h - pc) > np.abs(l - pc)) & (np.abs(h - pc) > np.abs(h - SHIFT(l, 1)))), np.abs(h - pc) + np.abs(l - pc) / 2 + np.abs(pc - SHIFT(o, 1)) / 4) * GREATER(np.abs(h - pc), np.abs(l - pc)), 20)+    # Extract unstacked data for cross-sectional processing
+    curr_c = panel['adj_close'].unstack('secid')
+    curr_h = panel['high'].unstack('secid')
+    curr_l = panel['low'].unstack('secid')
+    curr_v = panel['value'].unstack('secid')
+    curr_ret = panel['ret'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+
+    # 1. Microstructure: Amihud liquidity proxy for price impact
+    # Measures ruble-volume efficiency; higher impact suggests potential for price drift
+    amihud = (abs(curr_ret) / (curr_v + 1e-9)).rolling(20).mean()
+
+    # 2. Parkinson volatility normalization to dampen noisy signals during high-dispersion regimes
+    # Uses high-low range to estimate daily noise intensity
+    parkinson_vol = (np.log(curr_h / curr_l) ** 2).rolling(20).mean()
+
+    # 3. Macro Trend Tilt: 30-day USDRUB change standardized to capture regime drift
+    # Provides exposure to macro-regime sensitive alpha
+    usd_delta = usdrub.diff(30) / (usdrub.rolling(60).std() + 1e-9)
+    macro_tilt = np.tanh(usd_delta)
+
+    # 4. Construct raw alpha as a liquidity-impact anomaly modulated by macro-regime
+    # Inverting liquidity impact as high-impact stocks often mean-revert
+    raw_alpha = macro_tilt * (RANK(-1.0 * amihud) / (parkinson_vol + 1e-9))
+
+    # 5. Beta-neutralization to remove market-wide exposure
+    # We isolate idiosyncratic skill by subtracting beta-projected market return
+    beta = REGBETA(raw_alpha, mkt_ret, 60)
+    res_alpha = raw_alpha - beta.shift(1) * mkt_ret
+
+    # 6. Smoothing with DECAYLINEAR to optimize turnover and decay horizon
+    # A 60-bar window provides robust autocorrelation suitable for long-only books
+    final_alpha = DECAYLINEAR(res_alpha, 60)
+
+    # Continuous cross-sectional ranking
+    return RANK(final_alpha)
```

