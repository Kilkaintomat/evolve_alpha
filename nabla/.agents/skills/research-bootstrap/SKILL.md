---
name: research-bootstrap
description: Создать исследование Alpha Factory из идеи и шаблона, определить candidate/evaluator контракт и малые проверки. Не запускает эволюцию.
---

# Начало исследования

Читайте [MVP](../../../docs/product-specs/mvp.md) и
[шаблон](../../../templates/research-project/README.md).
Установите тип результата, данные, baseline и критерий опровержения.
Уточняйте существенные неизвестные, обратимые детали оформления выбирайте сами.

Создайте новый workspace по шаблону, не перезаписывая существующий. Запишите
assumptions в hypothesis.md. Разделите candidate, evaluator и data adapter.
Для фактора labels принадлежат evaluator; для стратегии нужны signal/fill time
и экономика исполнения. Сначала определите evaluator по [каталогу стратегий](../../../strategies/README.md).
Дневной `wf_calmar_ruonia` — `paris-baseline` и
[Paris Alpha portfolio](../../../backtests/paris-alpha/README.md); минутная пара CHMF–NLMK с ориентиром за 60 сессий (`pairs-minute-baseline`) —
[свечной контракт](../../../backtests/pairs-minute/README.md). Частота данных и
слово «парная» не позволяют взаимозаменять эти бэктесты.

candidate.py — заглушка. Реализуйте код, если это входит в задачу, и проверяйте
его на малом примере с заранее известным ответом. Не заменяйте неизвестные
параметры скрытыми defaults. Поиск требует согласованной оценки, бюджета и backend.

Завершайте путями к проекту, определённым контрактом, открытыми условиями,
выполненными проверками и следующим шагом.

Для новой минутной стратегии на акции по умолчанию сформируйте целевые позиции по контракту target-shares-v1 и передайте их в [target-shares generate/evaluate](../../../backtests/target-shares/README.md). Если цель задана в рублях, используйте [generate-rub](../../../backtests/target-shares/ruble-targets.md) для получения того же контракта в акциях. Если квант явно задаёт цели в долях капитала, используйте [target-weights](../../../backtests/target-weights/README.md). Зафиксируйте профиль исполнения до сравнения кандидатов. Для удержания позиции через дивиденд или сплит проверьте [учёт событий в выбранном профиле](../../../backtests/corporate-actions.md).

Для готового дневного baseline используйте [локальный цикл](../../../docs/local-research.md):
`dataset inspect`, версия входов через `dataset update`, baseline через `run`,
отдельные entry-filter candidates и последовательный `series`. Код кандидата
лежит вне reference, параметры — в отдельном config; выключенный фильтр должен
совпадать с baseline, будущие данные не должны менять прошлые решения.
Фильтр не меняет WF/costs и не оптимизируется внутри исходного WF.
Для volumes нужен проверенный sidecar; generic data fetch не заменяет дневной комплект.
