# Фактор `b56aacfe` — эксперимент exp_27

- прогон: приспособленность `f5_martin` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SCALE, TS_MEAN, TS_SUM, ZSCORE, SHIFT


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core price/volume components for feature construction
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. VWAP-Close divergence: captures mean-reversion signals relative to intraday value
    # Smoothed over 20 days to improve persistence over 1-day noise
    vwap_divergence = TS_MEAN(vw / c - 1.0, 20)

    # 2. Amihud-based liquidity filter: divide absolute return by value to sense price impact
    # Low turnover / high impact names should carry a premium in beta-neutral strategies
    amihud = TS_MEAN(ret.abs() / (val + 1e-6), 20)

    # Normalize components using ZSCORE to ensure stable cross-sectional weights
    # This mitigates the rigid turnover issue where one component dominates the cross-section
    factor = -ZSCORE(vwap_divergence) + ZSCORE(amihud)

    # Final scaling to maintain a consistent cross-sectional footprint
    return SCALE(factor)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -3.7980 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -3.6537 | она же до штрафа за оборот |
| `rank_ic` | +0.0097 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +2.7922 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1210 | RankICIR на окне допуска |
| `sharpe_val` | +0.4527 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5521 | Calmar там же |
| `mdd_val` | +0.4220 | максимальная просадка там же |
| `b2_sharpe` | +1.0682 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1675 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0564 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +57.7381 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9473 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01b29d01`; explore=`c2c04350`; inspirations=`a85a3af2`, `c2d51213`

## Why this mutation
The mutation shifts from high-turnover long-term price-volume correlations toward a more stable liquidity-based mechanism. By replacing the noisy 230-day correlation with a 20-day VWAP-close divergence and incorporating a liquidity-weighted rank, we aim to capture better beta-neutral alpha while reducing turnover regularizer impact.

## Insights used
- [mechanism_design][harmful][high]
- [new_mechanism][beneficial][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced high-latency long-term correlation with a 20-day VWAP-close divergence ratio.** — Long-term windows (230-day) in the parent were found to be noise-heavy and contributed to excessive signal turnover; shifting to 20-day windows aligns better with the 14.5-bar information decay horizon.
2. **Integrated an Amihud-style liquidity metric by normalizing price returns by trading value.** — Microstructure frictions are better captured by value-weighted returns than raw price movements; this reduces reliance on noisy raw price ranking and improves Beta-Neutral book stability.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `b56aacfe` | 2 | evolved | -3.7980 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/01b29d01.py
+++ child/b56aacfe.py
@@ -1,16 +1,26 @@
-"""Alpha#32 (Kakushadze 2016): (scale(((sum(close, 7) / 7) - close)) + (20 * scale(correlation(vwap, delay(close, 5), 230)))).
-
-Data: close, vwap.
-Source: arXiv:1601.00991 Appendix A.
-"""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import SCALE, TS_SUM, SHIFT, TS_CORR
+from helper import SCALE, TS_MEAN, TS_SUM, ZSCORE, SHIFT
 
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    c = panel["close"].unstack("secid")  # цены закрытия
-    vw = panel["vwap"].unstack("secid")  # средневзвешенная цена дня (vwap)
-    return SCALE(TS_SUM(c, 7) / 7 - c) + 20.0 * SCALE(TS_CORR(vw, SHIFT(c, 5), 230))  # реверсал к недельному среднему плюс долгая связь vwap с лагом close+    # Extracting core price/volume components for feature construction
+    c = panel['close'].unstack('secid')
+    vw = panel['vwap'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+
+    # 1. VWAP-Close divergence: captures mean-reversion signals relative to intraday value
+    # Smoothed over 20 days to improve persistence over 1-day noise
+    vwap_divergence = TS_MEAN(vw / c - 1.0, 20)
+
+    # 2. Amihud-based liquidity filter: divide absolute return by value to sense price impact
+    # Low turnover / high impact names should carry a premium in beta-neutral strategies
+    amihud = TS_MEAN(ret.abs() / (val + 1e-6), 20)
+
+    # Normalize components using ZSCORE to ensure stable cross-sectional weights
+    # This mitigates the rigid turnover issue where one component dominates the cross-section
+    factor = -ZSCORE(vwap_divergence) + ZSCORE(amihud)
+
+    # Final scaling to maintain a consistent cross-sectional footprint
+    return SCALE(factor)
```

