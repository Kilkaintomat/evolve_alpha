# Банковское обновление idea-loop и Python-сидов

Базовая поставка — `8ec2493` ветки `feature/evo-report-plot`. Исходники с обновлением — `b14b8d7`.
Один ZIP подходит для объединённого проекта и для распакованной локальной сборки Windows.
`repo.patch` обновляет рабочие скиллы Наблы, каталог скиллов и пример трёх сидов.
`local.patch` обновляет содержимое уже распакованного каталога `nabla-local`.

Откройте PowerShell в корне установленного проекта или в папке `nabla-local`. Там находится `scripts\evolution_prompt_builder.py`. Нужен доступный `git.exe`. Следующий блок сам выбирает патч и проверяет его применимость до записи файлов.

```powershell
$zip = (Resolve-Path -LiteralPath (Read-Host 'Путь к скачанному idea-loop-seeds.zip')).Path
$delta = Join-Path $env:TEMP ('idea-loop-' + [guid]::NewGuid().ToString('N'))
Expand-Archive -LiteralPath $zip -DestinationPath $delta -ErrorAction Stop
if (!(Test-Path -LiteralPath '.\scripts\evolution_prompt_builder.py')) { throw 'Откройте корень установленного проекта' }
$file = if (Test-Path -LiteralPath '.\scripts\run_alpha.sh') { 'repo.patch' } else { 'local.patch' }
$patch = Join-Path $delta $file
git apply --check --binary --whitespace=nowarn -- $patch
if ($LASTEXITCODE -eq 0) { git apply --binary --whitespace=nowarn -- $patch }
```

В GigaCode откройте `nabla`. Для проверки на уже имеющейся панели напишите «Примени /seed-run к experiments/demo/alpha158-seeds/pool.json на TRAIN-панели из указанной папки. Покажи статус KMID, ROC5 и VMA5». Ожидается `TRAIN: 3/3` на комплектной синтетической панели, число мутаций равно нулю.

Для работы со своим корпусом напишите «Проведи /idea-loop по моим материалам. Из итогового result.json возьми три карточки test, собери через /seed-implement три Python-файла и проверь их через /seed-run на моей TRAIN-панели». Когда одобренных идей меньше трёх, скилл показывает фактическое количество. Для подготовки прогона передайте полученный pool.json в /evolution-prompt-builder.

[Скачать дельту](idea-loop-seeds.zip) · SHA-256 `5c50688f0b291094304b7d34353334ed8660cac0077272e6958a7deda205cab9`
