---
name: research-report
description: Подготовить отчёт Alpha Factory по run artifacts, сравнить с baseline и описать графики с проверяемыми источниками. Для завершённых и ошибочных прогонов.
---

# Отчёт и визуализация

Читайте [шаблон](../../../templates/research-project/report.md), run record
и конкретные артефакты. Если запуска не было, сохраняйте статус «не запускалось».
Для метрики укажите файл/поле. Несопоставимые evaluator/data/split версии
не объединяйте в таблицу улучшений.

Покажите baseline, кандидатов, число попыток, ошибки/invalid, бюджет и ограничения.
Разделяйте gross/net, факторные диагностики и PnL стратегии, sample и full run.
Отрицательные результаты сохраняйте.

Графики строятся под вопрос: сравнение одинаковых периодов, coverage/missingness,
распределение всех попыток. Подпишите units, timezone, период, costs и источник.
Не соединяйте gaps как непрерывную историю. Используйте инструменты проекта: дневной runner создаёт performance.png через
matplotlib, performance.json и report.md исходными metric functions.
Непостроенный график — предложение.

Укажите команду воспроизведения и пробелы. Вывод reject/iterate/предложить проверку
должен иметь основание; отчёт не заменяет независимую приёмку SimOps.

Для [минутных целей в акциях](../../../backtests/target-shares/README.md) сопоставьте report.md и performance.json с исполнениями в fills.parquet и капиталом в account.parquet. Укажите профиль из manifest.json. Для воспроизведения повторите evaluate с сохранёнными барами и bundle в новом каталоге. В профиле с [корпоративными событиями](../../../backtests/target-shares/corporate-actions-v1.md) сверьте также журнал начислений.

Для дневной серии читайте [runbook](../../../docs/local-research.md),
manifest каждого run и comparison.json. Сравнение CLI проверяет входы, evaluator,
адаптеры, зависимости, настройки и даты. CAGR/drawdown считаются по portfolio_value,
capital_return — по capital_end / INITIAL_CAPITAL; это разные величины.
Sharpe/alpha исходного evaluator — относительно RUONIA. Не приписывайте улучшение
фильтру при изменившихся данных или бюджете. Все trials находятся в optimization.json;
параметры фильтра фиксированы в request.json, серия не является независимым holdout.
