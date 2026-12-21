# Путь можно переопределить через переменную окружения GUIDE_NOTE.
note := env("GUIDE_NOTE", home_directory() / "Документы/Obsidian/Сплавленская буря/Сеттинг/Путеводитель по Сплавню.md")

# Обновить текст, оглавление и ссылки в index.html. Пример: just update "/путь/Путеводитель по Сплавню.md"
update source=note:
    python3 scripts/update.py {{quote(source)}}

# Обновить сайт и отправить только изменения index.html на GitHub Pages.
publish source=note: (update source)
    #!/bin/sh
    set -eu
    test "$(git branch --show-current)" = main || { echo "Для публикации перейдите на ветку main."; exit 1; }
    git diff --check HEAD -- index.html
    if ! git diff --quiet HEAD -- index.html; then
        git commit --only -m "Обновить путеводитель по заметке «Путеводитель по Сплавню»" -- index.html
    fi
    git push origin main
