# Обновление банковского демо

[Скачать дельту](bank-demo.zip). База — `089cb0a` ветки `feature/evo-report-plot` после поставки idea-loop. При базе `8ec2493` сначала примените предыдущую дельту `idea-loop-seeds.zip`. Для чистой установки можно сразу взять свежий `bank-transfer/nabla-local-evolution.zip`.

В PowerShell откройте корень проекта с папками `scripts` и `nabla`. Нужен Git for Windows. Код ниже выбирает патч для объединённого checkout или распакованного `nabla-local` и проверяет применимость перед обновлением.

```powershell
$zip = (Resolve-Path -LiteralPath (Read-Host 'Путь к bank-demo.zip')).Path
$tempDir = Join-Path $env:TEMP ('evo-demo-' + [guid]::NewGuid().ToString('N'))
Expand-Archive -LiteralPath $zip -DestinationPath $tempDir -ErrorAction Stop
if (!(Test-Path -LiteralPath 'scripts\evolution_prompt_builder.py')) { throw 'Откройте корень движка' }
$name = if (Test-Path -LiteralPath 'scripts\run_alpha.sh') { 'repo.patch' } else { 'local.patch' }
$patch = Join-Path $tempDir $name
git apply --check --binary --whitespace=nowarn -- $patch
if ($LASTEXITCODE) { throw 'Эта дельта не применима к текущей установке' }
git apply --binary --whitespace=nowarn -- $patch
if ($LASTEXITCODE) { throw 'Обновление не применилось' }
```

После обновления откройте `docs/bank-demo.md` или `demo.md` из ZIP. Там восемь запросов в GigaCode. Если в уже работающем окружении эволюции отсутствуют SciPy, statsmodels, matplotlib или ReportLab, доступны [дополнительные колёса для Windows 3.12 x64](https://github.com/Kilkaintomat/evolve_alpha/tree/feature/evo-report-plot/bank-transfer/demo-wheels-win312).
