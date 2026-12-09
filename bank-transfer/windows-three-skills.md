# Три скилла GigaCode на Windows без интернета

Инструкция для уже установленной сборки `evolve_alpha + nabla` со скиллами. В контур достаточно перенести этот файл. Положите файл в папку `nabla` рядом с `AGENTS.md`. Откройте её в GigaCode и отправьте сообщение «Примени windows-three-skills.md к этой копии. Покажи изменённые пути. Проверь промпт и PDF, затем найди завершённый прогон для final-select».

Все команды ниже выполняются в PowerShell **из корня evolve_alpha**, где лежат `start-nabla.ps1`, `scripts` и `nabla`. Если терминал открыт в `nabla`, поднимитесь на один уровень. Для промпта и портфеля используйте уже настроенный Python движка. В примерах это `.\.venv\Scripts\python.exe`. Для PDF нужен Windows-лаунчер полной сборки и его локальный комплект `distribution\nabla-windows-x86_64`. Короткий архив `nabla-local-evolution.zip` предназначен для запуска эволюции и содержит другой набор файлов.

## Что и куда добавить

В каждой из трёх карточек ниже добавьте Windows-инструкцию сразу **после второго** разделителя `---`, которым заканчивается YAML-заголовок. Сохраните исходное описание и остальные инструкции. Если строки уже есть, повторять их не нужно. При отсутствии карточки в `.gigacode` возьмите соответствующий `SKILL.md` из установленного `nabla\.agents\skills`.

| Карточка в установленном проекте | Текст для GigaCode |
| --- | --- |
| `nabla/.gigacode/skills/evolution-prompt-builder/SKILL.md` | На Windows перейди в корень evolve_alpha. Выполни `.\.venv\Scripts\python.exe -X utf8 .\scripts\evolution_prompt_builder.py prepare --out "<новая папка>"`. Для описания конкретной задачи добавь `--task "<путь к UTF-8 YAML>"`. Для одного переносимого промпта достаточно этого вызова. Покажи путь к `prompt.md`. Добавляй `--config` только для пакета под конкретный прогон с доступными панелью и конфигом стратегии. |
| `nabla/.gigacode/skills/final-select/SKILL.md` | На Windows перейди в корень evolve_alpha. Используй `.\.venv\Scripts\python.exe -X utf8 .\nabla\.agents\skills\final-select\scripts\select_portfolio.py --run ".\experiments\exp_<N>"` с номером завершённого эксперимента. Используй сохранённое правило отбора. Верни дату, путь к `last_positions.csv` и `manifest.json`. Если экспорт неполный, назови отсутствующий файл. |
| `nabla/.gigacode/skills/evo-report/SKILL.md` | На Windows перейди в корень evolve_alpha. Запускай `.\start-nabla.ps1 evo-report --input "<полный путь к прогону или снимку>" --out "<новая папка, полный путь>" --format both --human-detail both`. Верни пути к `SUMMARY.pdf`, `REPORT.pdf` и `report.json`. Лаунчер использует комплектный ReportLab. |

В **`scripts/refresh_plots.py`**, в функции **`run_env`**, замените следующие выражения. Параметры оценки и правила отбора остаются в паспорте и конфиге прогона. Для путей импорта `os.pathsep` выберет `;` в Windows и `:` в Linux.

| Найти | Подставить |
| --- | --- |
| `PYTHONPATH=f"{ROOT / 'src'}:{ROOT / 'src/gigaevo_core'}"` | `PYTHONPATH=os.pathsep.join(map(str, (ROOT / "src", ROOT / "src/gigaevo_core")))` |
| `f"{contract}:{env['PYTHONPATH']}"` | `os.pathsep.join((str(contract), env["PYTHONPATH"]))` |
| `ALPHA_PANEL_DIR=meta["panel_dir"]` | `ALPHA_PANEL_DIR=os.environ.get("NABLA_REPLAY_PANEL_DIR") or meta["panel_dir"]` |

Последняя строка позволяет указать новое расположение **той же** панели, если в паспорте записан Linux-путь. Установка переменной нужна только для такого архива. Сверьте идентичность панели с исходным прогоном по доступному манифесту или контрольным суммам. Задавайте путь только на время расчёта этого прогона.

## Как проверить

**Промпт.** Для быстрой проверки выполните команды ниже. Выходной файл должен содержать текст задания для эволюции. Модель, ключ и панель для этого вызова не нужны.

```powershell
$out = Join-Path $PWD ("prompt-" + [guid]::NewGuid().ToString("N"))
.\.venv\Scripts\python.exe -X utf8 .\scripts\evolution_prompt_builder.py prepare --out "$out"
if ($LASTEXITCODE) { throw "Prompt builder failed" }
Get-Content -Encoding UTF8 -LiteralPath (Join-Path $out 'prompt.md')
```

В GigaCode можно написать «Подготовь один промпт для эволюции парной стратегии. Менять можно только правило входа по спреду. Сохрани это ограничение в YAML для `--task` и покажи его в итоговом `prompt.md`». Для задания достаточно поля `subject`, ограничение можно передать в `mutable`.

**Отчёт.** Подставьте папку старого прогона, для которого уже сработал `--format machine`, либо папку его машинного отчёта с `report.json`. Укажите новую папку вывода.

```powershell
$run = (Resolve-Path -LiteralPath (Read-Host 'Папка прогона или снимка')).Path
$out = Join-Path $PWD ("report-" + [guid]::NewGuid().ToString("N"))
.\start-nabla.ps1 evo-report --input "$run" --out "$out" --format both --human-detail both
if ($LASTEXITCODE) { throw "Report failed" }
Get-Item -LiteralPath "$out\SUMMARY.pdf", "$out\REPORT.pdf", "$out\report.json"
```

В GigaCode можно написать «Собери по этому прогону краткий и полный PDF и машинный отчёт. Покажи пути и размеры файлов».

**Финальный портфель.** Для выбранного `experiments\exp_<N>` нужны `run_meta.json`, `run_status.json` с успешными эволюцией и экспортом, `selection_no_cluster.json`, согласованный с ним `stage2_report.json`, `finale_config.yaml`, код допущенных альф в `all_elites\<id>\strategy.py` и исходная панель TRAIN/VAL. Для альф с контрактными хелперами нужен соответствующий `src\alpha_factors_run\exp<N>`. Штатный селектор вызывает локальный `git.exe` для записи версии. Если в архиве есть только финальные сиды, запросите у владельца выгрузку стадии 2 и недостающие файлы того же прогона. Пустой список допущенных альф означает пустой портфель.

```powershell
$run = (Resolve-Path -LiteralPath (Read-Host 'Папка experiments\exp_<N>')).Path
$previousPanel = $env:NABLA_REPLAY_PANEL_DIR
try {
    # По умолчанию используем путь из паспорта этого прогона.
    Remove-Item Env:\NABLA_REPLAY_PANEL_DIR -ErrorAction SilentlyContinue
    # Если та же панель переехала, раскомментируйте строку с её локальным путём.
    # $env:NABLA_REPLAY_PANEL_DIR = (Resolve-Path -LiteralPath 'D:\data\panel_ready_v2').Path
    .\.venv\Scripts\python.exe -X utf8 .\nabla\.agents\skills\final-select\scripts\select_portfolio.py --run "$run"
    if ($LASTEXITCODE) { throw "Final selection failed" }
} finally {
    $env:NABLA_REPLAY_PANEL_DIR = $previousPanel
}
```

В GigaCode можно написать «Найди завершённый прогон с экспортом стадии 2, собери портфель по сохранённому правилу и покажи позиции с весами на последнюю дату. Если комплект неполный, перечисли недостающие файлы и номер прогона». При успешном расчёте результат появится в новом подкаталоге `experiments\exp_<N>\final_select\`.
