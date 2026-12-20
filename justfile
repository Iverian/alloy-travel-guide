# Путь можно переопределить через переменную окружения GUIDE_NOTE.
note := env("GUIDE_NOTE", home_directory() / "Документы/Obsidian/Сплавленская буря/Сеттинг/Сплавень.md")

# Обновить текст, оглавление и ссылки в index.html. Пример: just update "/путь/Сплавень.md"
update source=note:
    python3 scripts/update.py {{quote(source)}}

# Обновить сайт и отправить только изменения index.html на GitHub Pages.
publish source=note: (update source)
    #!/bin/sh
    set -eu
    test "$(git branch --show-current)" = main || { echo "Для публикации перейдите на ветку main."; exit 1; }
    git diff --check HEAD -- index.html
    if ! git diff --quiet HEAD -- index.html; then
        git commit --only -m "Обновить путеводитель по заметке «Сплавень»" -- index.html
    fi
    git push origin main
