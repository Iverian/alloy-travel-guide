"""Обновление текста путеводителя из Obsidian. Нужен Python 3.10+."""

import re
import sys
from html import escape, unescape
from pathlib import Path

INDEX = Path(__file__).resolve().parents[1] / "index.html"
HANDS = {"Тирс": "pen", "Ренна": "script", "Путеводитель": ""}
WIKI = re.compile(r"\[\[([^\]]+)\]\]")
# Форма названия в тексте по номеру ромба. Первый Круг описан до раздела о районах.
PLACES = {
    1: "Зала правосудия",
    2: "Горна семи стихий",
    3: "Музей лошадиных богов",
    4: "Котловище",
    5: "Первого Круга",
    6: "Верхний Водопад",
    7: "сад невесомости",
    8: "Старой печи",
    9: "площадь Два Глотка",
    10: "Нижние сходы",
    11: "Исподках",
    12: "Сухой причал",
    13: "Каменная Дорога",
    14: "Ковровом рынке",
    15: "Вверх тормашками",
    16: "Большой лестнице",
    17: "Окна на бурю",
    18: "Разборку",
    19: "Колодец",
    20: "Распряжки",
    21: "зал прибытия",
    22: "Новом причале",
    23: "Кладбище якорей",
    24: "остров Неугасимый",
    25: "Разгрузочную набережную",
    26: "Живых доках",
    27: "Девятых ворот",
    28: "Рубиновую Печь",
    29: "Огненные купальни",
    30: "Всемирном амбаре",
    31: "Первая борозда",
    32: "Отчий дом",
    33: "Большом зверином рынке",
    34: "Перевёртыш",
    35: "Грифоний двор",
    36: "усадьбу Казимира Малека",
    37: "Променад",
    38: "Потом снесут",
    39: "настоящая столовая",
}


def plain(line):
    """Сохранить подписи ссылок в тексте, убрать отдельные строки навигации."""
    if WIKI.search(line) and not WIKI.sub("", line).strip(" ·"):
        return ""
    return WIKI.sub(lambda m: m[1].split("|")[-1], line)


APPENDICES = (
    ("wealth", "Что тебе по карману в Сплавне", "Тирс"),
    ("renown", "Кто тебя знает в Сплавне", "Ренна"),
    ("cultures", "Архетипичные культуры Сплавня", None),
    ("careers", "Карьеры в Сплавне", None),
    ("loss", "Что у тебя отняли", None),
    ("abilities-and-weapons", "Способности и оружие", None),
    ("names", "Имена для игроков", None),
)


PARTS = {
    "abilities-and-weapons": (
        ("abilities", "Как ты использовал свои способности в Сплавне", "Способности классов"),
        ("weapons", "Оружие Сплавня", "Оружие Сплавня"),
    )
}


def player_pages(content, key, headings, body, toc, level=3):
    sections = {
        title: f"{key}-{n}"
        for n, title in enumerate(re.findall(r"^## (.+)$", content, re.M), 1)
    }

    def link(match):
        target, _, label = match[1].partition("|")
        for anchor, note, _ in APPENDICES:
            if target == note:
                return f'<a href="#{anchor}">{label or note}</a>'
        page, _, title = target.partition("#")
        anchors = sections if not page else headings
        if page not in ("", "Путеводитель по Сплавню") or title not in anchors:
            raise ValueError(f"Неизвестная ссылка в раздатке: {target}")
        return f'<a href="#{anchors[title]}">{label or title}</a>'

    def inline(text):
        text = WIKI.sub(link, escape(text))
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)

    body.append(f'<div class="handout {key}">')
    for block in re.split(r"\n\s*\n", content.strip()):
        lines = block.splitlines()
        if block.startswith("|"):
            body.append('<div class="name-table"><table>')
            for i, line in enumerate(lines):
                if i == 1:
                    continue
                cells = [c.strip() for c in line.strip("|").split("|")]
                if i == 0:
                    headers = cells
                    row = "".join(f'<th scope="col">{inline(c)}</th>' for c in cells)
                elif key in ("cultures", "loss"):
                    row = "".join(
                        f'<td data-label="{escape(label)}">{inline(c)}</td>'
                        for label, c in zip(headers, cells, strict=True)
                    )
                else:
                    row = "".join(f"<td>{inline(c)}</td>" for c in cells)
                body.append(f"<tr>{row}</tr>")
            body.append("</table></div>")
        elif lines[0] == "> [!info]":
            body.append('<ol class="guide-info questions">')
            for line in lines[1:]:
                question = re.fullmatch(r"> \d+\. (.+)", line)
                if not question:
                    raise ValueError(f"Проверьте вопрос: {line}")
                body.append(f"<li>{inline(question[1])}</li>")
            body.append("</ol>")
        elif block.startswith(("- ", "1. ")):
            ordered = block.startswith("1. ")
            tag = "ol" if ordered else "ul"
            questions = not ordered and all(line.endswith("?") for line in lines)
            cls = ' class="guide-info questions"' if questions else ""
            body.append(f"<{tag}{cls}>")
            for line in lines:
                body.append(f"<li>{inline(line.split(' ', 1)[1])}</li>")
            body.append(f"</{tag}>")
        else:
            for line in lines:
                if key == "careers" and not plain(line):
                    continue
                if line.startswith("## "):
                    title = line[3:]
                    anchor = sections[title]
                    toc.append(f'<a class="level3" href="#{anchor}">{escape(title)}</a>')
                    body.append(f'<h{level} id="{anchor}">{escape(title)}</h{level}>')
                elif line.startswith("### "):
                    body.append(f"<h4>{escape(line[4:])}</h4>")
                elif re.fullmatch(r"\*[^*]+\*", line):
                    body.append(f'<p class="original-name"><em>{escape(line[1:-1])}</em></p>')
                else:
                    body.append(f"<p>{inline(line)}</p>")
    body.append("</div>")


def appendices(folder, body, toc, headings):
    def markup(text):
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text))

    def read_handout(title):
        note = (folder / f"{title}.md").read_text(encoding="utf-8")
        props, end, content = note.partition("\n---\n")
        if not end or "доступ: игроки" not in props.splitlines():
            raise ValueError(f"Проверьте доступ к раздатке «{title}»")
        return content

    for number, (key, title, author) in enumerate(APPENDICES, 1):
        label = f"Приложение {number}. {title}"
        toc.append(
            f'<details><summary class="level2"><a href="#{key}">{label}</a></summary>'
        )
        body.append(f'<h2 id="{key}" class="appendix">{label}</h2>')
        if key in PARTS:
            for part, source, subtitle in PARTS[key]:
                toc.append(f'<a class="level3" href="#{part}"><b>{subtitle}</b></a>')
                body.append(f'<h3 id="{part}">{subtitle}</h3>')
                player_pages(read_handout(source), part, headings, body, toc, level=4)
            toc.append("</details>")
            continue
        content = read_handout(title)
        if author is None:
            player_pages(content, key, headings, body, toc)
            toc.append("</details>")
            continue
        hand = HANDS[author]
        section = 0
        for block in re.split(r"\n\s*\n", content.strip()):
            if block.startswith("*Приложение к [[Путеводитель по Сплавню"):
                continue
            if "[[" in block or "<!--" in block:
                raise ValueError(f"Проверьте ссылки и комментарии в «{title}»")
            if block.startswith("> [!info]"):
                body.append('<div class="guide-info">')
                listing = False
                for line in block.splitlines()[1:]:
                    text = line.removeprefix(">").strip()
                    item = re.fullmatch(r"\d+\. (.*)", text)
                    if item and not listing:
                        body.append('<ol class="questions">')
                    if listing and not item:
                        body.append("</ol>")
                    listing = bool(item)
                    if item:
                        body.append(f"<li>{markup(item[1])}</li>")
                    elif text:
                        body.append(f"<p>{markup(text)}</p>")
                if listing:
                    body.append("</ol>")
                body.append("</div>")
            elif block.startswith("## "):
                section += 1
                anchor = f"{key}-{section}"
                name = escape(block[3:])
                toc.append(f'<a class="level3" href="#{anchor}">{name}</a>')
                body.append(f'<h3 id="{anchor}" class="{hand}">{name}</h3>')
            else:
                body.append(f'<p class="{hand}">{markup(block)}</p>')
        toc.append("</details>")


def render(source, document, folder):
    # Свойства Obsidian остаются в хранилище.
    if source.startswith("---\n"):
        _, end, source = source[4:].partition("\n---\n")
        if not end:
            raise ValueError("Не закрыт блок свойств Obsidian")
    old = document.split("<article>")[1].split("</article>")[0]
    # Сохраняем адреса существующих глав даже при вставке новых разделов.
    ids = {
        unescape(title): key
        for key, title in re.findall(
            r'<h[234] id="section-(\d+)"[^>]*>(.*?)</h[234]>',
            re.sub(r"</?span[^>]*>", "", old),
        )
    }
    next_id = max(map(int, ids.values())) + 1
    headings = {}
    items = []
    seen = set()
    body, toc, legend = [], [], []
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    author = chapter = ""
    table = False

    def inline(text):
        text = escape(text)
        for number, name in PLACES.items():
            if number in seen or name not in text:
                continue
            if chapter != ("Город в центре Мироздания" if number == 5 else "Районы"):
                continue
            seen.add(number)
            text = text.replace(name, f'<span id="place-{number}">{name}</span>', 1)
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)

    for i, raw in enumerate(lines):
        if table and not raw.startswith("|"):
            body.append("</table>")
            table = False
        if raw.startswith("<!--"):
            match = re.fullmatch(r"<!-- Автор: (.+?) -->", raw)
            if match:
                author = HANDS[match[1]]
            continue
        if raw.startswith("|"):
            if raw.startswith("| ---"):
                continue
            cells = re.split(r"(?<!\\)\|", raw[1:-1])
            tag = "td" if table else "th"
            if not table:
                body.append("<table>")
                table = True
            values = [plain(c.strip().replace(r"\|", "|")) for c in cells]
            row = "".join(f"<{tag}>{inline(value)}</{tag}>" for value in values)
            body.append(f"<tr>{row}</tr>")
            continue

        line = plain(raw)
        if not line:
            continue
        if match := re.fullmatch(r"(#{2,4}) (.+)", line):
            level, title = len(match[1]), match[2]
            if title in headings:
                raise ValueError(f"Повторяется заголовок «{title}»")
            if level == 2:
                chapter = title
                if chapter == "Легенда карты":
                    continue
            if title not in ids:
                ids[title] = str(next_id)
                next_id += 1
            key = headings[title] = "section-" + ids[title]
            byline = re.fullmatch(r"<!-- Автор: (.+?) -->", lines[i + 1])
            if not byline:
                raise ValueError(f"После заголовка «{title}» не указан автор")
            hand = HANDS[byline[1]]
            cls = f' class="{hand}"' if hand else ""
            body.append(f'<h{level} id="{key}"{cls}>{inline(title)}</h{level}>')
            if level < 4:
                toc.append(f'<a class="level{level}" href="#{key}">{escape(title)}</a>')
            continue

        cls = f' class="{author}"' if author else ""
        if chapter == "Легенда карты":
            item = re.fullmatch(r"(\d+)\. (.+)", line)
            if not item or int(item[1]) != len(legend) + 1:
                raise ValueError(f"Проверьте нумерацию легенды у строки «{line}»")
            legend.append(item[2])
            items.append(
                f'<li{cls}><a href="#place-{item[1]}">{escape(item[2])}</a></li>'
            )
        elif line == ">":
            continue
        elif line.startswith("> "):
            text = inline(line[2:])
            if i and lines[i - 1] == ">" and body[-1].endswith("</blockquote>"):
                body[-1] = (
                    body[-1].removesuffix("</blockquote>")
                    + f"<br><br>{text}</blockquote>"
                )
            else:
                body.append(f"<blockquote{cls}>{text}</blockquote>")
        else:
            body.append(f"<p{cls}>{inline(line)}</p>")

    labels = re.findall(r'<a id="poi-\d+"[^>]* aria-label="([^"]+)"', document)
    if legend != list(map(unescape, labels)) or len(legend) != len(PLACES):
        raise ValueError("Легенда изменилась. Сверьте её с картой и списком PLACES.")
    if missing := PLACES.keys() - seen:
        names = ", ".join(f"{n}. {PLACES[n]}" for n in sorted(missing))
        raise ValueError(
            f"Не найдены упоминания ({names}). Проверьте PLACES в scripts/update.py."
        )

    def district(match):
        title = unescape(match[1])
        if title not in headings:
            raise ValueError(f"В заметке нет раздела для района «{title}»")
        return f'<a href="#{headings[title]}" aria-label="{match[1]}" class="area">'

    document = re.sub(
        r'<a href="#section-\d+" aria-label="([^"]+)" class="area">', district, document
    )
    appendices(folder, body, toc, headings)
    before, rest = document.split("<article>")
    document = (
        before
        + "<article>"
        + "\n".join(body)
        + "</article>"
        + rest.split("</article>")[1]
    )
    legend_start = document.index('<dialog id="places"')
    start = document.index("<ol>", legend_start) + len("<ol>")
    end = document.index("</ol>", start)
    document = document[:start] + "\n" + "\n".join(items) + "\n" + document[end:]
    start = '<nav><a class="level2" href="#start">Вольный город Сплавень</a>'
    before, rest = document.split(start)
    document = before + start + "\n".join(toc) + "</nav>" + rest.split("</nav>")[1]
    targets = set(re.findall(r'id="([^"]+)"', document))
    if broken := set(re.findall(r'href="#([^"]+)"', document)) - targets:
        raise ValueError(f"Нет адресатов для ссылок {broken}")
    return document


if __name__ == "__main__":
    try:
        original = INDEX.read_text(encoding="utf-8")
        note = Path(sys.argv[1])
        updated = render(note.read_text(encoding="utf-8"), original, note.parent / "Раздатки")
        if updated != original:
            INDEX.write_text(updated, encoding="utf-8")
            print("Путеводитель обновлён.")
        else:
            print("Текст уже совпадает с заметкой.")
    except (OSError, ValueError, KeyError, IndexError) as error:
        sys.exit(f"Не удалось обновить путеводитель. {error}")
