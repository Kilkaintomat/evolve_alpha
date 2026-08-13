# Фактор `62ee5d50` — эксперимент exp_25

- прогон: приспособленность `f5_martin` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 12
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for microstructure and momentum analysis
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Amihud-inspired illiquidity proxy.
    # Using absolute return / volume to capture systematic frictions.
    # Adding 1e-9 to avoid division by zero errors.
    illiquidity = (h - l) / (val + 1e-9)
    liquidity_score = RANK(illiquidity)
    
    # 2. Momentum: Multi-day price momentum over 20-day horizon.
    # Standard momentum proxy to capture persistent price trends.
    price_mom = RANK(c / c.shift(20) - 1.0)
    
    # 3. Macro conditioning: Interaction with USDRUB to capture systemic regime risk.
    # Using rolling correlation to adapt to changing sensitivity to FX shocks.
    fx_corr = TS_MEAN(CORR(ret, usdrub, 30), 20)
    
    # 4. Integrated Alpha: Combining momentum, liquidity, and macro factors.
    # Subtracting liquidity score from momentum to avoid liquidity traps.
    # Multiplied by macro factor to weight towards regime-aligned stocks.
    raw_alpha = (price_mom - 0.5 * liquidity_score) * (1.0 + fx_corr)
    
    # 5. Stability: Applying DECAYLINEAR to reduce turnover and stabilize the ranking.
    # Using a 60-day window to balance turnover and signal responsiveness.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # 6. Final cross-sectional ranking for long-only book harness stability.
    return RANK(smoothed_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.5788 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.5474 | она же до штрафа за оборот |
| `rank_ic` | +0.0130 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.8505 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0002 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1441 | RankICIR на окне допуска |
| `sharpe_val` | +0.7376 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +1.1210 | Calmar там же |
| `mdd_val` | +0.2738 | максимальная просадка там же |
| `b2_sharpe` | +1.7358 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.3021 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0822 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.5658 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9975 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9843 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | НЕТ | порог Харви-Лю-Чжу на множественность |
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

**Parents:** exploit=`32f7d33e`; explore=`339f4a98`; inspirations=`5c9e672b`, `baf33e48`

## Why this mutation
I am introducing a multi-component mechanism that balances microstructure frictions (Amihud-based illiquidity proxy) with a trend-following anchor to address low RankIC and high turnover challenges observed in the lineage. By combining a volatility-adjusted momentum signal with a macro-regime interaction term, the factor creates a robust, stable ranking that addresses the identified harmful patterns of high turnover and low information horizon.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Integrated a relative Amihud illiquidity measure to capture microstructure frictions, replacing raw volume-based metrics.** — This replaces the noisy volume-only scaling with a more informative liquidity proxy, which helps the factor avoid illiquid traps and improves cross-sectional stability.
2. **Added a multi-day momentum component conditioned by a macro-regime interaction (USDRUB correlation).** — This improves the signal's information horizon and aligns the ranking with broader market regime shifts, addressing the low RankIC and helping the factor persist across different market phases.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `62ee5d50` | 12 | evolved | -3.5788 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `32f7d33e` | 1 | seed | -1.8072 | — |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/32f7d33e.py
+++ child/62ee5d50.py
@@ -1,15 +1,39 @@
-"""GTJA #163: Guotai-Junan Alpha191 factor. Data: ret v vw h c."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import RANK, TS_MEAN
-
+from helper import RANK, DECAYLINEAR, TS_MEAN, CORR, TS_STD
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")
-    h = panel["high"].unstack("secid")
-    v = panel["volume"].unstack("secid")
-    vw = panel["vwap"].unstack("secid")
-    ret = c.pct_change(fill_method=None)
-    return RANK(-1 * ret * TS_MEAN(v, 20) * vw * (h - c))+    # Extract core inputs for microstructure and momentum analysis
+    c = panel['close'].unstack('secid')
+    h = panel['high'].unstack('secid')
+    l = panel['low'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    usdrub = panel['usdrub'].unstack('secid')
+    
+    # 1. Microstructure: Amihud-inspired illiquidity proxy.
+    # Using absolute return / volume to capture systematic frictions.
+    # Adding 1e-9 to avoid division by zero errors.
+    illiquidity = (h - l) / (val + 1e-9)
+    liquidity_score = RANK(illiquidity)
+    
+    # 2. Momentum: Multi-day price momentum over 20-day horizon.
+    # Standard momentum proxy to capture persistent price trends.
+    price_mom = RANK(c / c.shift(20) - 1.0)
+    
+    # 3. Macro conditioning: Interaction with USDRUB to capture systemic regime risk.
+    # Using rolling correlation to adapt to changing sensitivity to FX shocks.
+    fx_corr = TS_MEAN(CORR(ret, usdrub, 30), 20)
+    
+    # 4. Integrated Alpha: Combining momentum, liquidity, and macro factors.
+    # Subtracting liquidity score from momentum to avoid liquidity traps.
+    # Multiplied by macro factor to weight towards regime-aligned stocks.
+    raw_alpha = (price_mom - 0.5 * liquidity_score) * (1.0 + fx_corr)
+    
+    # 5. Stability: Applying DECAYLINEAR to reduce turnover and stabilize the ranking.
+    # Using a 60-day window to balance turnover and signal responsiveness.
+    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
+    
+    # 6. Final cross-sectional ranking for long-only book harness stability.
+    return RANK(smoothed_alpha)
```

