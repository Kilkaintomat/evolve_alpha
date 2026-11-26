# Автономный клиент NABLA для Windows x64

Архив CPython 3.12.13 взят из релиза python-build-standalone от 7 августа 2026 года. SHA-256 исходного архива совпадает с опубликованным значением `18bcc65b17921806b72cdc88bcf000bf67a2c99a8fc381fe1629f2b9ba56858d`. [Архив интерпретатора](https://github.com/astral-sh/python-build-standalone/releases/download/20260807/cpython-3.12.13%2B20260807-x86_64-pc-windows-msvc-install_only_stripped.tar.gz)

В `wheels/` находятся зависимости из [общего lock-файла](../../nabla/requirements-data.lock.txt), включая зависимости Windows и клиентский SDK `nabla-mdh-sdk==0.1.0+fa741588` из поставки NABLA. В `SHA256SUMS` перечислены все 40 wheels и интерпретатор. При первом запуске PowerShell проверяет каждый файл и устанавливает пакеты из этого каталога. [Первый запуск](../../START-HERE.md)
