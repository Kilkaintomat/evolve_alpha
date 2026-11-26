# Автономное окружение NABLA для Linux x86_64

`cpython-3.12.13.tar.gz` — исходный архив `cpython-3.12.13+20260807-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz` проекта python-build-standalone. SHA-256 архива совпадает с опубликованным дайджестом GitHub Releases: `506191be3ee7bd190a8834dcdc1b3bc70aab50608deccc711935aa007239cabd`. [Архив интерпретатора](https://github.com/astral-sh/python-build-standalone/releases/download/20260807/cpython-3.12.13%2B20260807-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz)

В `wheels/` находятся готовые wheel для CPython 3.12 по [полному lock-файлу NABLA](../../nabla/requirements-data.lock.txt) и wheel `nabla-mdh-sdk`, собранный из [вложенного исходного SDK](../../nabla/integrations/market-data/sdk/pyproject.toml). Архивы поставляются с исходными метаданными и файлами лицензий. Для проверки выполните `sha256sum --check SHA256SUMS` из этого каталога. [Инструкция для ноутбука](../../START-HERE.md)
