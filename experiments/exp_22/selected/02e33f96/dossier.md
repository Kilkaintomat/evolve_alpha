# Фактор `02e33f96` — эксперимент exp_22

- прогон: приспособленность `f2_ic` на книге `b1`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_kup`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 KUP: upper shadow, high minus the greater of open and close over open. qlib Alpha158DL.get_feature_config() feature; length of the upper wick above the body. Data: open, high, close."""
from __future__ import annotations

import pandas as pd

from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    h = panel["high"].unstack("secid")    # максимумы дня
    c = panel["close"].unstack("secid")   # цены закрытия
    return (h - GREATER(o, c)) / o  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.9182 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | -0.2242 | она же до штрафа за оборот |
| `rank_ic` | -0.0022 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -2.7741 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.1194 | RankICIR на окне допуска |
| `sharpe_val` | -0.0224 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.1991 | Calmar там же |
| `mdd_val` | +0.4825 | максимальная просадка там же |
| `b2_sharpe` | -1.1297 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1616 | накопленная доходность B2 |
| `b2_realized_beta` | +0.0735 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +277.6076 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.1186 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | НЕТ | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | НЕТ | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_kup`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

