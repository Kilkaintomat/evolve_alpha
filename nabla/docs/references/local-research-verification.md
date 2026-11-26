# Проверка локального исследовательского цикла

Дата: 2026-11-13. Python 3.12.13, существующий lock, локальные рыночные файлы.
В этом прогоне не проверяли подключение к источникам и работу в GigaCode.
Команды и границы: [runbook](../local-research.md).

## Реальные прогоны

CHMF–NLMK, запрос 2014–2015, исходный `wf_calmar_ruonia`, 2 trials/окно.
Каждый run: 13 studies / 26 trials; 400 строк портфеля 2014-05-30..2015-12-30.
Фиксированы WF100/step30/performance50, комиссии 3 bps, RUONIA и исходная бухгалтерия.

| Вариант | Capital return | Комиссии, RUB | Исход |
|---|---:|---:|---|
| baseline | 21.2378% | 5561.51 | complete |
| volatility | 18.1793% | 3985.05 | complete, хуже baseline |
| relative-volume | 21.0296% | 3761.95 | complete, хуже baseline |

Это capital_end / INITIAL_CAPITAL − 1, включая исходную экономику cash/RUONIA,
не чистый доход пары. Значения не используются как подтверждение доходности.
Итоговые артефакты: `artifacts/local-research-final/` (локально, вне Git),
каждый run около 20–22 секунд на этой машине. PNG просмотрен, читается.
Серия сохраняет все три исхода, report, comparison, метрики, portfolio, trials,
request и manifests. Объёмы: 1000 symbol-day наблюдений из имеющихся минутных
CHMF/NLMK 2014/2015; полнота сессий не доказана.

Выключенный volatility entry-filter точно совпал с baseline по всем значениям
portfolio.csv (колонки сопоставлены по имени) и optimization.json. Новый baseline
также точно совпал с ранее сохранённым `artifacts/demo-final/paris-baseline`.
Новые performance outputs дополнительно проверены на `paris-market-kalman`:
complete, 500 строк; его warm-up отличается, поэтому в рейтинге серии он не участвует.

## Версии дневных данных

Coverage для 2014–2015: 500 общих дат цен/MCFTRR, пропусков цен относительно
этого календаря нет; RUONIA отсутствует на 8 датах этого календаря. Обработка
ставки/лага остаётся исходной. Верхние границы всего набора: цены/MCFTRR 2026-06-01,
RUONIA 2026-06-05. Последнее dividend event не доказывает полноту CA.

Из реальных файлов создан отдельный срез по 2014-12-31 в `data/demo-refresh/before`,
затем добавлена имеющаяся история до конца файлов в `data/demo-refresh/after`.
По 2884 строки цен на ногу, 2866 MCFTRR, 2802 RUONIA и 272 события дивидендов;
конфликтов не было. Значения нового набора совпали с полными исходными файлами.
Прогон на обновлённой версии точно совпал с baseline по портфелю и trials.
Это локальное дополнение уже имеющимися файлами, не сетевая загрузка.

## Проверки поведения

- 30 tests верхнего уровня: 26 passed, 4 optional gRPC transport tests skipped
  без QUANT_MAIN_ROOT (их прежняя проверка описана в [data verification](data-verification.md)).
- 12 upstream-тестов minute evaluator passed.
- Новые тесты проверяют гейт целых эпизодов, no-op, prefix invariance фильтров,
  невалидные features, версии без перезаписи, conflicts/revisions, дубли, hashes
  и отказ от сравнения разных входов/дат/кода или failed runs.
- Price importer проверен на **синтетическом unit-test provider** через настоящий
  normalized materialize pipeline: numeric trade-ID ordering, две ноги, сохранение
  supplements, отказ от intraday sample/tampered Parquet, явный конфликт истории
  и сохранение parent lineage при update. Для этого прогона соединение с источником не использовалось.
- 31 pinned reference source hash совпал; check_repo и skill validators прошли.

На рыночных данных предстоит проверить следующий маршрут: `data fetch` с подтверждёнными units/периодом/бюджетом →
`import-prices` с подготовленными supplements → `update` новой версии → `run`.
Last-trade price может отличаться от прежнего daily close; конфликт нельзя молча
подавлять. Целый запрошенный день не доказывает полноту ответа источника.
