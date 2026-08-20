# Фактор `79c2d242` — эксперимент exp_23

- прогон: приспособленность `f3_icir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 5
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import SHIFT, RANK, REGBETA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack raw panel data
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Price-VWAP Deviation (Microstructure): Captures temporary price inefficiency relative to volume
    price_vwap_dev = (c / (vwap + 1e-12)) - 1.0

    # 2. Amihud Liquidity Factor: Normalize by turnover to identify quality information
    amihud = (ret.abs() / (val + 1e-12)).rolling(20).mean()
    liquidity_factor = 1.0 / (1.0 + amihud * 1e6)

    # 3. Volatility Scaling: Stabilize the signal by penalizing unstable periods
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-8)

    # 4. Composite Additive Alpha: Combine signals independently to maintain RankIC robustness
    # Use ZSCORE to make components comparable across the cross-section
    raw_alpha = ZSCORE(price_vwap_dev) + ZSCORE(liquidity_factor) + ZSCORE(vol_scale)

    # 5. Beta-Residualization: Explicitly remove market-wide sensitivity for idiosyncratic alpha
    # Use a long-window beta to avoid high turnover
    beta = REGBETA(raw_alpha, mkt, 252)
    resid_alpha = raw_alpha - beta.shift(1) * mkt

    # 6. Final Ranking: The continuous cross-sectional signal
    return RANK(resid_alpha)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.6017 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.0830 | она же до штрафа за оборот |
| `rank_ic` | -0.0009 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5426 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.2069 | RankICIR на окне допуска |
| `sharpe_val` | +0.1980 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5352 | Calmar там же |
| `mdd_val` | +0.3087 | максимальная просадка там же |
| `b2_sharpe` | -0.0799 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.0213 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0857 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +207.4964 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5121 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9977 | доля вселенной с непустым значением фактора |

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
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0b0f0fe0`; explore=`d147b395`; inspirations=`30496885`, `14332e50`

## Why this mutation
I am replacing the unstable multiplicative signal interaction with a robust additive, normalized framework and introducing a volatility-scaling term to improve consistency. By incorporating specific liquidity metrics (Amihud) and explicit beta-residualization, I address the identified market-beta bias and high turnover issues simultaneously.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_reduction][fragile][high]
- [performance_gap][harmful][high]
- [path_quality][beneficial][medium]

## Concrete changes from the parent
1. **Transitioned from multiplicative signal combination to additive, Z-scored components.** — Multiplicative interactions (A * B * C) amplify noise and create extreme outliers in the ranking; additive combination allows for controlled contribution from idiosyncratic signals and better stability.
2. **Integrated explicit beta-neutralization using 252-day REGBETA.** — Explicitly removing market beta exposure aligns the factor with stock-specific alpha, addressing the performance gap observed in the B2 book.
3. **Introduced a volatility-scaling term (inverse of trailing 20-day standard deviation) and an Amihud-based liquidity factor.** — Scaling by volatility improves consistency during turbulent regimes, while the liquidity factor ensures we only over-weight more reliable, high-liquidity names.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `79c2d242` | 5 | evolved | -0.6017 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/0b0f0fe0.py
+++ child/79c2d242.py
@@ -1,11 +1,34 @@
-"""GTJA #95: Guotai-Junan Alpha191 factor. Data: val."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_STD
-
+from helper import SHIFT, RANK, REGBETA, TS_STD, ZSCORE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    val = panel["value"].unstack("secid")
-    return TS_STD(val, 20)+    # Unstack raw panel data
+    c = panel['close'].unstack('secid')
+    v = panel['volume'].unstack('secid')
+    ret = panel['ret'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+    val = panel['value'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+
+    # 1. Price-VWAP Deviation (Microstructure): Captures temporary price inefficiency relative to volume
+    price_vwap_dev = (c / (vwap + 1e-12)) - 1.0
+
+    # 2. Amihud Liquidity Factor: Normalize by turnover to identify quality information
+    amihud = (ret.abs() / (val + 1e-12)).rolling(20).mean()
+    liquidity_factor = 1.0 / (1.0 + amihud * 1e6)
+
+    # 3. Volatility Scaling: Stabilize the signal by penalizing unstable periods
+    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-8)
+
+    # 4. Composite Additive Alpha: Combine signals independently to maintain RankIC robustness
+    # Use ZSCORE to make components comparable across the cross-section
+    raw_alpha = ZSCORE(price_vwap_dev) + ZSCORE(liquidity_factor) + ZSCORE(vol_scale)
+
+    # 5. Beta-Residualization: Explicitly remove market-wide sensitivity for idiosyncratic alpha
+    # Use a long-window beta to avoid high turnover
+    beta = REGBETA(raw_alpha, mkt, 252)
+    resid_alpha = raw_alpha - beta.shift(1) * mkt
+
+    # 6. Final Ranking: The continuous cross-sectional signal
+    return RANK(resid_alpha)
```

