# Фактор `8f13229d` — эксперимент exp_30

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a191_171`)
- поколение: 1
- роль в библиотеке stage-3: в библиотеке комбайнера, знак +1
- модель мутации: —

## Код

```python
"""GTJA #171: Guotai-Junan Alpha191 factor. Data: l c o h."""
from __future__ import annotations

import pandas as pd



def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel["close"].unstack("secid")
    o = panel["open"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    return -1 * (l - c) * o ** 5 / ((c - h) * c ** 5)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -4.5530 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +3.1124 | она же до штрафа за оборот |
| `rank_ic` | +0.0311 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | +20.8746 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | +0.3310 | RankICIR на окне допуска |
| `sharpe_val` | +0.4309 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1828 | Calmar там же |
| `mdd_val` | +0.3959 | максимальная просадка там же |
| `b2_sharpe` | -4.2341 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.6783 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0154 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +3066.2 | годовой оборот сигнальной книги |
| `rank_autocorr` | -0.0131 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
| `coverage` | +0.9221 | доля вселенной с непустым значением фактора |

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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a191_171`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

