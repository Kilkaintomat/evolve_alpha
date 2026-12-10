---
name: idea-loop
description: Провести цикл генерации и независимого ревью торговых идей по источникам кванта, собрать result.json и передать одобренные карточки для реализации в Python.
---

# Цикл идей

Работай из каталога `nabla`. Сохрани исходный вопрос и материалы с локаторами в `source.md` нового каталога исследования. Если квант дал готовый цикл, открой его `result.json` и продолжай с запрошенного этапа.

1. Для первого раунда используй [idea-research](../idea-research/SKILL.md). Сохрани карточки в `round-1/ideas.json`, затем выполни `python -X utf8 .agents/skills/idea-review/scripts/loop.py freeze "ПУТЬ_К_ЦИКЛУ" 1`.
2. Передай корпус, карточки и `handoff.json` независимому рецензенту по [idea-review](../idea-review/SKILL.md). Получив `round-1/review.json`, выполни `python -X utf8 .agents/skills/idea-review/scripts/loop.py next "ПУТЬ_К_ЦИКЛУ" 1`.
3. Если появился `round-2/request.json`, доработай только запрошенные ID. Повтори фиксацию и независимое ревью с номером раунда 2. [Порядок передачи файлов](../idea-review/USAGE.md)
4. Верни путь к `result.json` и итоговые решения по ID. Когда квант просит три Python-сида, передай результат в [seed-implement](../seed-implement/SKILL.md). Если есть TRAIN-панель и нужна проверка, вызови [seed-run](../seed-run/SKILL.md). Для подготовки эволюции передай полученный `pool.json` в [evolution-prompt-builder](../evolution-prompt-builder/SKILL.md).
