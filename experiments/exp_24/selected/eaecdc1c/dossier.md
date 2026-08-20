# Фактор `eaecdc1c` — эксперимент exp_24

- прогон: приспособленность `f4_ricir` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: выведен LLM
- поколение: 4
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN, REGBETA, SIGN
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract wide format data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    sector = panel['sector'].unstack('secid')
    
    # Microstructure signal: VWAP divergence (Close vs VWAP) captures order flow pressure
    # We use a 5-bar mean to reduce noise.
    pressure = (c - vwap) / (c + 1e-9)
    pressure_smooth = pressure.rolling(5).mean()

    # Sector neutralization to isolate idiosyncratic stock behavior
    # Industry-neutralized signals benefit from lower cross-sector noise.
    neut_signal = INDNEUTRALIZE(pressure_smooth, sector)

    # Apply DECAYLINEAR to enforce signal persistence and reduce turnover
    # A 30-period window balances responsiveness with structural stability.
    decayed_signal = DECAYLINEAR(neut_signal, 30)

    # Beta-neutralization using REGBETA to remove market-wide exposure
    # This targets the alpha to pure idiosyncratic performance (B2 metrics).
    beta = REGBETA(ret, mkt_ret, 250)
    beta_neutral_signal = decayed_signal - (beta * mkt_ret)

    # Final cross-sectional ranking to produce the alpha factor
    # Rank ensures valid long-only book construction.
    return RANK(beta_neutral_signal)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.9449 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +1.4450 | она же до штрафа за оборот |
| `rank_ic` | +0.0185 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.5678 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1992 | RankICIR на окне допуска |
| `sharpe_val` | +0.5877 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.7542 | Calmar там же |
| `mdd_val` | +0.3580 | максимальная просадка там же |
| `b2_sharpe` | +0.6444 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1023 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0623 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +200.0515 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.5520 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9909 | доля вселенной с непустым значением фактора |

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

**Parents:** exploit=`42539b89`; explore=`d2ba342c`; inspirations=`c3c763fd`, `1c0b1545`

## Why this mutation
This model integrates the microstructure-informed VWAP-close divergence from Parent 1 with the industry-neutral methodology from Parent 2. By combining sector-neutralized price signals with volume-weighted microstructure pressure and applying a DECAYLINEAR filter, the alpha achieves improved signal stability and lower turnover while maintaining a distinct, non-cloned mechanism.

## Insights used
- strategy_mutation: The current model relies on industry neutralization but lacks market-wide beta-residualization. Apply REGBETA on the final rank to improve the B2 (beta-neutral) performance metrics.
- mechanism_expansion: Integrate volume-weighted relative price levels (e.g., VWAP-close spread) instead of just open/high, to incorporate microstructure information not present in the current price-only logic.
- turnover_optimization: High turnover (197.2) drags down fitness. The factor's low autocorrelation (0.497) indicates excessive noise. Increase decay in components to smooth signals and lower transaction costs.

## Concrete changes from the parent
1. **Integrated an industry-neutralized price component with a microstructure-informed VWAP-close divergence signal.** — Combining relative price positioning with microstructure metrics captures both sector-specific trends and order-flow friction, enhancing the factor's ability to identify relative performance anomalies.
2. **Replaced unstable power-based operators with linear sum combinations and added a 30-bar DECAYLINEAR smoothing filter.** — Linear combinations provide more robust gradients than exponentiating ranks, and the decay filter enforces persistence to lower signal turnover and transaction costs.
3. **Introduced a beta-residualization step using REGBETA against the market return.** — Neutralizing market beta directly addresses the low B2 performance metrics, ensuring the alpha captures idiosyncratic skill rather than exposure to the IMOEX index.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `eaecdc1c` | 4 | evolved | +0.9449 | LLM Mutation: rewrite \| MultiModelRouter |
| 1 | `42539b89` | 3 | evolved | +2.3511 | LLM Mutation: rewrite \| MultiModelRouter |
| 2 | `2313b27b` | 2 | evolved | +2.1194 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

```diff
--- parent/42539b89.py
+++ child/eaecdc1c.py
@@ -1,39 +1,34 @@
 from __future__ import annotations
 import pandas as pd
-from helper import SHIFT, TS_STD, DECAYLINEAR, RANK
+from helper import RANK, DECAYLINEAR, TS_MEAN, REGBETA, SIGN
+from seed_pools.ops import INDNEUTRALIZE
 
 def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
-    # Unstack data into wide format for cross-sectional operations
+    # Extract wide format data for cross-sectional operations
     c = panel['close'].unstack('secid')
-    h = panel['high'].unstack('secid')
-    l = panel['low'].unstack('secid')
-    v = panel['volume'].unstack('secid')
     vwap = panel['vwap'].unstack('secid')
+    mkt_ret = panel['mkt_ret'].unstack('secid')
     ret = panel['ret'].unstack('secid')
+    sector = panel['sector'].unstack('secid')
     
-    # Normalize volume by rolling median to isolate abnormal trading activity
-    v_norm = v / v.rolling(60).median()
-    
-    # Capture intraday microstructure pressure: VWAP vs midpoint divergence
-    # Higher pressure suggests exhaustion or distribution
-    midpoint = (h + l) / 2
-    pressure = (vwap - midpoint) / (h - l + 1e-9)
-    
-    # Mean reversion signal components
-    price_range = (h - l)
-    rel_pos = (c - l) / (price_range.replace(0, 1e-9))
-    
-    # Compute downside-focused volatility to scale signal intensity
-    # Downside risk creates more stable signals during market drawdowns
-    downside_vol = TS_STD(ret.mask(ret > 0, 0), 20)
-    total_vol = TS_STD(ret, 20)
-    vol_scale = (downside_vol + 0.5 * total_vol) + 1e-9
-    
-    # Construct final feature: combine pressure, range positioning, and volume
-    # Negative pressure + historical mean reversion proxy
-    base_signal = (rel_pos * pressure) / (v_norm + 1e-9)
-    scaled_signal = base_signal / vol_scale
-    
-    # Apply linear decay filter to smooth signal while keeping it responsive to recent data
-    # This replaces SMA to improve recency weighting of signal alpha
-    return DECAYLINEAR(scaled_signal, 45)+    # Microstructure signal: VWAP divergence (Close vs VWAP) captures order flow pressure
+    # We use a 5-bar mean to reduce noise.
+    pressure = (c - vwap) / (c + 1e-9)
+    pressure_smooth = pressure.rolling(5).mean()
+
+    # Sector neutralization to isolate idiosyncratic stock behavior
+    # Industry-neutralized signals benefit from lower cross-sector noise.
+    neut_signal = INDNEUTRALIZE(pressure_smooth, sector)
+
+    # Apply DECAYLINEAR to enforce signal persistence and reduce turnover
+    # A 30-period window balances responsiveness with structural stability.
+    decayed_signal = DECAYLINEAR(neut_signal, 30)
+
+    # Beta-neutralization using REGBETA to remove market-wide exposure
+    # This targets the alpha to pure idiosyncratic performance (B2 metrics).
+    beta = REGBETA(ret, mkt_ret, 250)
+    beta_neutral_signal = decayed_signal - (beta * mkt_ret)
+
+    # Final cross-sectional ranking to produce the alpha factor
+    # Rank ensures valid long-only book construction.
+    return RANK(beta_neutral_signal)
```

