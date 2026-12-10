# Навыки агента

| Навык | Для какой задачи |
|---|---|
| [data-discovery](data-discovery/SKILL.md) | Доступные данные, покрытие и ограничения |
| [data-download](data-download/SKILL.md) | Локальная выборка gRPC/ClickHouse и SQL |
| [ruonia-download](ruonia-download/SKILL.md) | Дневная ставка ЦБ и даты публикации |
| [mcftrr-download](mcftrr-download/SKILL.md) | Дневные закрытия MCFTRR из MOEX ISS |
| [research-bootstrap](research-bootstrap/SKILL.md) | Начать исследование и выбрать правила оценки |
| [research-report](research-report/SKILL.md) | Отчёт по существующим результатам |
| [idea-loop](idea-loop/SKILL.md) | Провести цикл исследования и ревью до итоговых решений по идеям |
| [seed-implement](seed-implement/SKILL.md) | Реализовать три идеи в Python и собрать пул родителей |
| [seed-run](seed-run/SKILL.md) | Проверить каждый сид на TRAIN перед эволюцией |
| [evolution-prompt-builder](evolution-prompt-builder/SKILL.md) | Собрать стартовые сиды, подготовить промпт и проверить план запуска эволюции |
| [evo-launch](evo-launch/SKILL.md) | Проверить план и запустить эволюцию на Linux |
| [final-select](final-select/SKILL.md) | Получить позиции и веса завершённого прогона |
| [evo-formula](evo-formula/SKILL.md) | Добавить числовую формулу и график в отчёт |
| [evo-report](evo-report/SKILL.md) | Отчёт и переносимый снимок эволюции |
| [evo-plot](evo-plot/SKILL.md) | Графики по эпохам и окнам из архива эволюции |
| [idea-research](idea-research/SKILL.md) | Сформулировать торговые гипотезы по локальным источникам и доработать их по замечаниям критика |
| [idea-review](idea-review/SKILL.md) | Проверить гипотезы и решить, какие допустить к эксперименту, доработать или отклонить |

Семь дополнительных скиллов для данных и спецификаций перечислены в [составе офлайн-обновления](../../docs/bank-skills.md).

Каждый навык описывает порядок работы агента. Какие инструкции GigaCode может загружать автоматически, предстоит проверить на рабочем компьютере. [Совместимость с CLI](../../docs/design-docs/agent-compatibility.md).

Для команды GigaEvo — [как добавить навык для подготовки пула или отправки задания](../../integrations/gigaevo/README.md#как-команде-добавить-skill).
