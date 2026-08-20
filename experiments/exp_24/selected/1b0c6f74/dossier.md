# Фактор `1b0c6f74` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 3
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs for volume-price interplay
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Calculate microstructure indicator: deviation of price from volume-weighted average
    # This captures short-term price pressure relative to liquidity flow
    price_pressure = (close / vwap) - 1

    # Use rank-based abnormal volume to emphasize institutional participation
    abnormal_vol = RANK(vol) / RANK(vol.rolling(20).mean())

    # Combine as a price-volume interplay signal
    raw_signal = price_pressure * abnormal_vol

    # Residualize against market returns to isolate idiosyncratic alpha
    # Beta estimated on 252 bars as per standard market-neutral requirements
    beta = REGBETA(raw_signal, mkt, 252)
    residual_signal = raw_signal - (beta * mkt)

    # Normalize across the cross-section to maintain stable rank dynamics
    norm_signal = ZSCORE(residual_signal)

    # Apply light EMA smoothing to improve signal robustness without excessive persistence
    # 10-bar span chosen to be more responsive than the previous 20-bar volatility clone
    return EMA(norm_signal, 10)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +2.4239 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +2.4543 | она же до штрафа за оборот |
| `rank_ic` | +0.0205 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.8121 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1993 | RankICIR на окне допуска |
| `sharpe_val` | +0.5385 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.8396 | Calmar там же |
| `mdd_val` | +0.2897 | максимальная просадка там же |
| `b2_sharpe` | +0.1248 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.0139 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0476 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +12.1579 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.9979 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Hybrid

**Parents:** exploit=`d35bbcb6`; explore=`71a55c47`; inspirations=`af7c81a8`, `b33ba2bc`

## Why this mutation
I am introducing a beta-neutral volume-price interplay factor that replaces the redundant volatility clone. By using internal residualization with market returns and a microstructure-inspired volume-weighted price ratio, the factor improves stock-specific skill while reducing style crowding.

## Insights used
- Current volatility factor (TS_STD(value, 20)) has a style_max_corr of 0.984. It is a redundant style clone. The mechanism must shift to non-canonical price-volume interactions to reduce library crowding.
- The beta-neutral book B2 underperforms (b2_net_pnl: -0.4678). The factor has strong index exposure. Apply internal residualization using REGBETA(val, mkt_ret, 252) to improve stock-specific skill.
- Consider microstructure anomalies using Amihud liquidity or Corwin-Schultz spreads (high/low ratios). These measures are distinct from simple time-series volatility and are currently underrepresented.

## Concrete changes from the parent
1. **Implemented residualization of the core signal using market return projection to isolate idiosyncratic performance; specifically applied REGBETA with a 252-bar window.** — This directly addresses the high index exposure of the previous factor, ensuring the signal captures stock-specific dynamics and improving beta-neutral book performance.
2. **Replaced simple time-series volatility with a normalized price-volume interaction metric using VWAP-to-Close ratio interacted with abnormal volume.** — This shift away from canonical style anchors (volatility) into microstructure-based signals reduces style correlation and aligns with the need for non-redundant mechanisms.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `1b0c6f74` | 3 | evolved | +2.4239 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/d35bbcb6.py
+++ child/1b0c6f74.py
@@ -1,11 +1,32 @@
-"""GTJA #95: Guotai-Junan Alpha191 factor. Data: val."""
 from __future__ import annotations
-
 import pandas as pd
-
-from helper import TS_STD
-
+from helper import RANK, ZSCORE, EMA, REGBETA
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    val = panel["value"].unstack("secid")
-    return TS_STD(val, 20)+    # Extract inputs for volume-price interplay
+    close = panel['adj_close'].unstack('secid')
+    vwap = panel['vwap'].unstack('secid')
+    vol = panel['volume'].unstack('secid')
+    mkt = panel['mkt_ret'].unstack('secid')
+
+    # Calculate microstructure indicator: deviation of price from volume-weighted average
+    # This captures short-term price pressure relative to liquidity flow
+    price_pressure = (close / vwap) - 1
+
+    # Use rank-based abnormal volume to emphasize institutional participation
+    abnormal_vol = RANK(vol) / RANK(vol.rolling(20).mean())
+
+    # Combine as a price-volume interplay signal
+    raw_signal = price_pressure * abnormal_vol
+
+    # Residualize against market returns to isolate idiosyncratic alpha
+    # Beta estimated on 252 bars as per standard market-neutral requirements
+    beta = REGBETA(raw_signal, mkt, 252)
+    residual_signal = raw_signal - (beta * mkt)
+
+    # Normalize across the cross-section to maintain stable rank dynamics
+    norm_signal = ZSCORE(residual_signal)
+
+    # Apply light EMA smoothing to improve signal robustness without excessive persistence
+    # 10-bar span chosen to be more responsive than the previous 20-bar volatility clone
+    return EMA(norm_signal, 10)
```

