# Фактор `6fdaac26` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_150`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""GTJA #150: Guotai-Junan Alpha191 factor. Data: c h l v."""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    return (c + h + l) / 3 * v
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -2.1678 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.3236 | она же до штрафа за оборот |
| `rank_ic` | +0.0032 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +4.9445 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.0598 | RankICIR на окне допуска |
| `sharpe_val` | +0.7058 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.3507 | Calmar там же |
| `mdd_val` | +0.4080 | максимальная просадка там же |
| `b2_sharpe` | -4.9852 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.7149 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0370 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +996.5581 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.8350 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +1.0000 | доля вселенной с непустым значением фактора |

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
**Seed factor** (`seed_a191_150`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

