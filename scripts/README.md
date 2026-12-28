# Сборка дипломной работы

Скрипты для сборки отчёта в `.docx`. Исходные файлы отчёта лежат в `docs/thesis/`.
Сборка двухступенчатая: `pandoc` конвертирует Markdown в `.docx`, затем `postprocess.py`
применяет стили через `python-docx` — поля, шрифт, интервалы, отступы списков и таблиц.

## Состав

```
scripts/
├── build.sh                # Скрипт для сборки
├── postprocess.py          # Постобработка DOCX через python-docx
├── crossref_config.yaml    # Локализация подписей для pandoc-crossref
└── README.md               # Этот файл
```

## Требования

- [Pandoc](https://pandoc.org/installing.html) версии 2.11 и новее;
- Python 3.8 и новее;
- пакет `python-docx` — устанавливается через `pip install python-docx`;
- `pandoc-crossref` (опционально) — для автонумерации рисунков и таблиц;
  без него сборка не прерывается, но подписи не нумеруются.

## Установка

### Linux / macOS

```bash
# Debian / Ubuntu
sudo apt install pandoc python3 python3-pip
pip3 install python-docx

# Fedora
sudo dnf install pandoc python3 python3-pip
pip3 install python-docx

# macOS (Homebrew)
brew install pandoc
pip3 install python-docx
```

`pandoc-crossref` удобно ставить через `cabal`, `brew` или загрузкой бинарника с
[страницы релизов](https://github.com/lierdakil/pandoc-crossref/releases) —
версия должна соответствовать установленному Pandoc.

### Windows

Скачайте установщик Pandoc с [официального сайта](https://pandoc.org/installing.html),
затем в PowerShell:

```powershell
python -m pip install python-docx
```

Сборка выполняется в WSL либо в Git Bash — `build.sh` использует bash.

## Запуск

```bash
./scripts/build.sh
```

Результат: `docs/thesis/Диплом.docx`. Имя файла можно переопределить
первым аргументом:

```bash
./scripts/build.sh docs/thesis/Дипломная_работа.docx
```

После сборки откройте `.docx` в Word и обновите поле оглавления: `Ctrl+A`, `F9`.
Титульный лист добавляется в Word вручную.

## Оформление исходников

Несколько приёмов, которые применяются прямо в Markdown:

- **Не ставить `---` между абзацами.** Pandoc превращает их в горизонтальную черту,
  которая в отчёте выглядит лишней.
- **Не нумеровать «Введение» и приложения.** Заголовок пишется как
  `# Введение {-}` или `# Приложение А. Глоссарий {-}`. Суффикс `{-}` отключает
  нумерацию для конкретного заголовка, `--number-sections` его не трогает.
- **Файлы `NN_*.md` собираются все подряд.** Если файл тестовый и не должен
  попадать в итоговый документ, переименуйте его так, чтобы имя не начиналось
  с двух цифр и подчёркивания (например, `test_01.md`).

