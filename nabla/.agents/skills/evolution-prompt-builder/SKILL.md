---
name: evolution-prompt-builder
description: Подготовить эволюцию к запуску из внешних сидов или собрать один промпт для мутаций. Поддерживает локальные и серверные альфы, передачу пула парной или другой стратегии. Также prompt-builder.
---

# Подготовка эволюции

Если квант просит подготовить прогон, собери сиды, настрой конфиг и проверь план. В корне полной сборки или Windows ZIP перейди в каталог `nabla`. В отдельном репозитории Наблы работай из его корня. В PowerShell используй Python окружения движка.

```sh
# Локальные альфы, пример с двумя источниками и лимитом в три мутации
python .agents/skills/evolution-prompt-builder/scripts/prepare.py --runner local --seeds "/path/to/seeds" --seeds "/path/to/best.py" --panel "/path/to/panel" --mutations 3 --out prepared
# Linux, параметры модели и исследования из серверного YAML
python .agents/skills/evolution-prompt-builder/scripts/prepare.py --runner native --config /path/to/run.yaml --seeds /path/to/initial_seeds --name 123 --out prepared-server
# Пара или другой оценщик — комплект для лончера этой стратегии
python .agents/skills/evolution-prompt-builder/scripts/prepare.py --runner handoff --task strategies/pairs-minute/prompt-task.yaml --seeds strategies/pairs-minute/baseline/candidate.py --out prepared-pair
```

Передавай пользовательские пути через отдельные `--seeds`. Подходят доступные машине файлы Python, папки с программами, `index.json`, `pool.json`, локальный `summary.json` с элитами или `selection_no_cluster.json` со списком допущенных. Для прежнего эксперимента выбирай указанный квантом набор: исходный `initial_seeds`, все `all_elites` или отбор из манифеста. При неоднозначности уточни набор. ZIP с одним набором сидов передай напрямую. Если указано только название, найди набор среди доступных файлов. Для сетевой папки используй её путь на машине, где запущен движок. Если квант хочет штатные сиды, передай только `--runner`: будет использован пул из конфига.

Для альф скрипт сохраняет отдельный пул, конфиг, промпт и `prepared.json` с источниками и SHA-256. Он сам вызывает лончер с `--dry-run`. Верни количество уникальных сидов, пути к пулу и промпту, результат проверки и команду запуска. Локальный лимит по умолчанию — одна мутация; `--mutations 0` оставляет только оценку сидов. Если квант попросил запустить, используй тот же скрипт с `launch --prepared prepared`. Режим `handoff` возвращает `pool.json`, папку родителей и промпт для отдельного оценщика.

## Только промпт

Перед стартом подготовь один `prompt.md` для мутации. Без входных файлов цель поиска альфы — F2 (RankIC со штрафом за оборот сигнала), итоговый портфель — B2. Для другой стратегии возьми её собственную цель.

Из конфига, карточки стратегии или задания кванта возьми область изменений, доступные в момент решения входы, формат выхода и критерий оценки с направлением оптимизации. Перенеси заданные ограничения. Уточняй только то, что меняет смысл задачи, например должен ли результатом быть режим пары или веса двух ног.

Из корня Наблы вызови скрипт с подходящим входом. В PowerShell используй `python` или путь к Python движка. Он находит встроенный движок или соседний каталог `evolve_alpha`. Другой путь можно задать через `NABLA_EVOLVE_ROOT`.

```sh
# Альфа F2 для портфеля B2 по умолчанию
python .agents/skills/evolution-prompt-builder/scripts/prepare.py --out "$OUT"
# Альфы: один промпт и совместимый с лончером пакет с привязкой к конфигу и сидам
python .agents/skills/evolution-prompt-builder/scripts/prepare.py --config "$RUN_CONFIG" --out "$PACK"
# Подготовленный пул любой стратегии: файл prompt_file рядом с pool.json
python .agents/skills/evolution-prompt-builder/scripts/prepare.py --pool "$HANDOFF/pool.json"
# Любая стратегия по краткому описанию
python .agents/skills/evolution-prompt-builder/scripts/prepare.py --task "$TASK_YAML" --out "$OUT"
```

Для проверки на штатном родителе пары из каталога `nabla` выполни:

```sh
python .agents/skills/evolution-prompt-builder/scripts/prepare.py --task strategies/pairs-minute/prompt-task.yaml --parent strategies/pairs-minute/baseline/candidate.py --out pair-prompt
```

При подготовке переносимого промпта для конкретной мутации `--parent` добавляет полный исходник. Для многократного использования опусти его. Критерий пары бери из её оценщика.

К `--pool` можно добавить `--task`. Используй фактическое определение цели и единицы измерения из карточки оценщика. Если известен только ярлык «fitness», уточни критерий у кванта перед подготовкой специализированного промпта. С конфигом альфы входы, выход и цель уже заданы. Дополнить их можно описанием объекта (`subject`), области изменений (`mutable`) и ограничений (`constraints`). Если квант указал профиль мутации альфы (`balanced_v1`, `improve_v1`, `explore_v1`), передай его через `--request`.

Верни текст или путь к нему и SHA-256. Для альфы верни идентификатор проверенного пакета из вывода команды. При запуске из evolve_alpha лончер принимает `--prompt-pack "$PACK" --prompt-pack-id "$PACK_ID"`. Код родителей добавит движок при мутации. Торговые гипотезы готовит `idea-research`.
