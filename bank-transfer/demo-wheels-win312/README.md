# Дополнительные колёса для Windows x64 и CPython 3.12

Пакеты дополняют уже работающее окружение локальной эволюции версии `089cb0a`. [Стадия 2, 44 МиБ](stage2.zip) содержит SciPy, statsmodels и patsy. [Графики и PDF, 21 МиБ](report.zip) содержит matplotlib, ReportLab и их дополнительные зависимости. [Контрольные суммы архивов](SHA256SUMS).

Распакуйте нужные ZIP в одну папку. Из корня обновлённого движка запустите в PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install --no-index --find-links 'D:\wheelhouse' -r requirements.local.txt
```

Офлайн-резолвер pip для Windows проверил полный список зависимостей по этим ZIP и колёсам предыдущей версии. Для чистого Python потребуется также базовый набор из прежнего requirements.local.txt. Полный wheelhouse для чистого окружения можно подготовить вне контура командой `py -3.12 -m pip download --only-binary=:all: -r requirements.local.txt -d wheelhouse`.
