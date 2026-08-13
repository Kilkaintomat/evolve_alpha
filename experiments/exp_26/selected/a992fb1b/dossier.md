# Фактор `a992fb1b` — эксперимент exp_26

- прогон: приспособленность `f1_net_pnl` на книге `b2`, книга чемпиона `long_only`, пороги допуска `ensemble`
- происхождение: сид пула опубликованных альф (`seed_a158_klen`)
- поколение: 1
- роль в библиотеке stage-3: не вошёл в библиотеку
- модель мутации: —

## Код

```python
"""Alpha158 KLEN: candle range, high minus low over open. qlib Alpha158DL.get_feature_config() feature; total daily amplitude normalised by the opening level. Data: open, high, low."""
from __future__ import annotations

import pandas as pd


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    o = panel["open"].unstack("secid")    # цены открытия
    h = panel["high"].unstack("secid")    # максимумы дня
    lo = panel["low"].unstack("secid")   # минимумы дня
    return (h - lo) / o  # итоговый признак Alpha158 (wide begin x secid)
```

## Метрики отбора

| метрика | значение | что это |
|---|---|---|
| `fitness` | -0.2827 | приспособленность (с вычетом штрафа за оборот) |
| `fitness_core` | +0.2556 | она же до штрафа за оборот |
| `rank_ic` | -0.0185 | средний ранговый IC на бета-резидуальной доходности |
| `ic_tstat_nw` | -5.2405 | t-статистика IC с поправкой Ньюи-Уэста (окно допуска) |
| `deflated_sharpe` | +0.0000 | Deflated Sharpe с поправкой на число испытаний |
| `rank_icir_val` | -0.2210 | RankICIR на окне допуска |
| `sharpe_val` | -0.1743 | Sharpe книги top-10/drop-1 на окне допуска |
| `calmar_val` | +0.0908 | Calmar там же |
| `mdd_val` | +0.5131 | максимальная просадка там же |
| `b2_sharpe` | -1.1892 | Sharpe бета-нейтральной книги B2 |
| `b2_net_pnl` | -0.1973 | накопленная доходность B2 |
| `b2_realized_beta` | +0.1303 | реализованная бета B2 (проверка нейтральности) |
| `signal_turnover_ann` | +215.2945 | годовой оборот сигнальной книги |
| `rank_autocorr` | +0.4835 | автокорреляция рангов лаг-1 (медленный сигнал ближе к 1) |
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
| `autocorr_pass` | НЕТ | автокорреляция рангов не ниже порога |
| `sign_agreement_pass` | да | знак полного IC совпадает со знаком торгуемого хвоста |
| `fit_consistency_pass` | да | качество на обучении согласуется с окном допуска |
| `block_consistency_pass` | да | устойчивость по блокам (диагностика) |
| `leak_ok` | да | статический скан и префиксный повтор не нашли заглядывания вперёд |

## Как фактор получен
**Seed factor** (`seed_a158_klen`) from the published-alpha pool that bootstraps the archive. Hand-written, not LLM-evolved.

## Цепочка происхождения

Сид: предков нет.

