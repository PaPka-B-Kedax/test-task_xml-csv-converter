Скрипт для конвертации реестра начислений из формата XML в CSV по ТЗ.

Проект покрыт unit-тестами (pytest).

Проверяются:

* Поиск дубликатов
* Проверка периода и суммы

Требования:

- Python 3.13+
- Pytest 9.0

Перед запуском, установить зависимости:

```bash
   pip install -r requirements.txt
```

Запуск:

```bash
python main.py "путь к xml файлу"
```

Например:

```bash
python main.py "C:\data\input.xml"
```

Запуск тестов:

```bash
pytest
```
