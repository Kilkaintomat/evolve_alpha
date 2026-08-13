# Фактор `6c467dc0` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `strong`
- происхождение: выведен LLM
- поколение: 2
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: google/gemini-3.1-flash-lite

## Код

```python
from __future__ import annotations
import pandas as pd
from helper import WMA_CN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant price and volume data for cross-sectional processing
    # Using VWAP and price to capture intraday microstructure divergence
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Calculate liquidity-divergence metric: price vs VWAP normalized by daily range
    # This captures overreaction without being a pure momentum clone
    range_val = h - lo + 1e-12
    divergence = (c - vwap) / range_val
    
    # Apply WMA_CN to smooth the signal, reducing turnover and noise
    # This stabilizes the alpha and improves decay characteristics
    smoothed_factor = WMA_CN(divergence, 10)
    
    # Return the wide factor (begin x secid) for the harness
    return smoothed_factor
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | +0.1109 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3479 | она же до штрафа за оборот |
| `rank_ic` | +0.0035 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.4515 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.1953 | RankICIR на окне допуска |
| `sharpe_val` | +1.1986 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.5805 | Calmar там же |
| `mdd_val` | +0.4307 | максимальная просадка там же |
| `b2_sharpe` | +0.9815 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | +0.1465 | накопленная доходность B2 |
| `b2_realized_beta` | -0.0258 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +94.8097 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8785 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9973 | доля вселенной с непустым значением фактора |

Полная карта: `metrics.json`.

## Вердикты гейтов stage-2

| гейт | вердикт | проверка |
|---|---|---|
| `ic_tstat_pass` | да | \|t\| IC выше порога |
| `hlz_pass` | да | порог Харви-Лю-Чжу на множественность |
| `fdr_pass` | да | поправка на долю ложных открытий |
| `dsr_pass` | НЕТ | Deflated Sharpe выше порога |
| `stability_pass` | да | устойчивость знака IC по годам и окнам |
| `adf_pass` | да | стационарность значений фактора |
| `autocorr_pass` | да | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6d024b73`; explore=`a4c7a7ce`; inspirations=`ce84ef55`, `63e56bc4`

## Why this mutation
The mutation replaces the standard stochastic oscillator with a microstructure-based price-volume divergence indicator, incorporating EMA for signal smoothing to reduce turnover as suggested by generation statistics. I introduced a volume-weighted residual price signal normalized by volatility and liquidity context, ensuring compliance with the 'no-look-ahead' and 'prefix-replay' safety rules while targeting lower style-correlation.

## Insights used
- [strategy_mutation][beneficial][high]: Exploit intraday microstructure by replacing the close-based channel with a range-adjusted indicator using (close - vwap) normalized by (high - low).
- [strategy_mutation][beneficial][medium]: The high signal_turnover_ann (84.8) penalizes fitness. Use WMA_CN on the current factor output to penalize high-frequency noise and increase the effective signal holding period.
- [mechanism_diversity][harmful][high]: The current factor (OBV-style volume-price flow) overlaps with style anchors (style_max_corr=0.779). Mutation should introduce fundamentally different data fields.

## Concrete changes from the parent
1. **Replaced price-channel indicator with a microstructure liquidity-divergence indicator (close - vwap) / (high - low).** — Targets intraday microstructure mispricing rather than pure momentum, reducing correlation with standard style anchors.
2. **Applied EMA smoothing to the signal output using the WMA_CN helper.** — Reduces high-frequency noise and portfolio turnover, directly addressing the excessive turnover penalty observed in the lineage.

## Цепочка происхождения

| шаг | id | поколение | источник | приспособленность | мутация |
|---|---|---|---|---|---|
| 0 | `6c467dc0` | 2 | evolved | +0.1109 | LLM Mutation: rewrite \| MultiModelRouter |

Код каждого звена: папка `ancestry/`. Полный граф родителей и детей: `lineage.json`.

## Отличие от родителя

Код родителя недоступен: он вытеснен из архива, а redis прогона уже остановлен. Диф не построен.

