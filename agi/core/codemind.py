# -*- coding: utf-8 -*-
"""Знание собственного кода: карта кода как данные системы (этап 118, R17 — шаг 1).

Ступень R17 «Знание собственного кода» (docs/Лестница AGI.md, этаж 6
«Собственный код» — столп миссии, требование 8 цели: самоулучшение
структуры). Первый шаг: собственное устройство становится ЗНАНИЕМ
системы. До этапа карта кода (docs/CODE_MAP.md — карточки «модуль —
кирпичик — вход/выход/функция») была документацией для человека;
система о собственной структуре отвечала только пределами (этап 111:
«вот до куда могу») и умениями («что ты умеешь» — строки каталога).
Теперь вопросы «как ты ищешь факты», «какой у тебя модуль памяти»,
«из чего ты состоишь» отвечаются ПО КАРТЕ КОДА — с источником
«мой код» и дословными строками карты, не пересказом наизусть.

Формат данных — сам docs/CODE_MAP.md, без копии в data/: карта
живёт в репозитории рядом с кодом и обновляется тем же шагом, что
и код (правило методики: изменил функцию — обнови её строку здесь
в том же шаге). Чтение ленивое и один раз на встречу: модуль
грузится только в момент вопроса о коде, старт не тяжелее
(требование 12: домашние условия). Разбор — маленькие кирпичики:

- _sections(text) — карточки «модуль»: заголовки «## <файл> — …»
  и их строки до следующего заголовка (декодер секций, как у ветвей
  восприятия: свой формат — свой маленький декодер);
- _brick_rows(section_lines) — строки-кирпичики таблиц «| `имя` | …»;
- _module_of(фраза) — какой модуль спросили: по корню слова фразы
  против имён файлов и их русских названий (morph.stem — общий
  кирпичик, как у форм фактов); «память» находит memory.py
  («память (ОЗУ + файл)»), «факт» — triples.py и facts.py —
  честно показываются оба (двух кандидатов не выбираем наугад).

Правила честности (как у всех ветвей):

- в ответе — дословные строки карты («мой код»), не пересказ:
  уверенность «уверен» — цитата собственных данных;
- карты нет/не читается — честное «карты кода у меня нет» без
  выдумки (файл docs/CODE_MAP.md положен в репозитории, но чтение
  может не удасться — файлы иногда недоступны);
- вопрос не о коде — None (мышление идёт дальше по порядку);
- слово вопроса не нашлось в карте — честное «в карте кода нет
  модуля про это», с примером, как спросить.

Вопрос узнаётся оборотами CODE_PREFIXES («как ты …», «какой у тебя
модуль …», «из чего ты состоишь» …). Это вопрос О СЕБЕ, как «что
ты не умеешь» (пределы): маршрут selfask, после пределов и до
мнения — сначала «я» целиком, потом взгляд по теме. Хвост оборота
«как ты …» — тема вопроса («ищешь факты», «мыслишь»): ищется
в кирпичиках карты по корню («ищешь» -> «ищет»). Ответ называет
найденное своими словами карты: имена кирпичиков и их функции.

Модуль — ветвь мышления (как limits): ни про консоль, ни про
хранение не знает; карта читается через ..system (files, paths —
импорт только вниз).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from . import morph, text

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .state import AppState

# Обороты вопроса о собственном коде. «е»/«ё» — оба варианта
# (нормализация регистр убирает, «ё» сохраняет). Обороты длинные
# и однозначные: голое «как ты …» НЕ оборот — иначе перехватит
# живые вопросы других ветвей («как ты играешь» — ветвь миров,
# «как ты думаешь» — мнение); «как дела» — рефлекс (идёт раньше).
CODE_PREFIXES = (
    "как ты устроена",
    "как ты устроен",
    "как работает твой ",
    "как устроена твоя ",
    "как устроен твой ",
    "какой у тебя модуль ",
    "какой модуль у тебя ",
    "какие у тебя модули",
    "какие модули у тебя",
    "из чего ты состоишь",
    "из чего состоит твоя программа",
    "какая у тебя структура",
    "какая у тебя архитектура",
)

# Слова, которые в остатке после оборота не меняют вопрос.
REST_WORDS = ("сейчас", "точно", "прямо", "вообще", "на самом деле")

# Сколько строк карты показывается в ответе — потолок честности:
# остальное названо числом, не спрятано.
SHOWN_BRICKS = 6

# Минимальное общее начало основ, чтобы считать их одной основой
# без скелета («факт»/«факты» — точный корень и так равен).
MIN_ROOT_PREFIX = 4

# Глагольные окончания-хвосты (основы глаголов «ищешь»/«ищет»/«ищут»
# — одна основа «ищ»; morph.stem про них не знает, они не в ENDINGS).
VERB_TAILS = ("ешь", "ешься", "ет", "ут", "ют", "ат", "ят", "ла", "ло")


# Гласные для проверки хвоста основы (окончание начинается с гласной,
# суффикс «ник» — с согласной: разные слова не объединяются).
VOWELS = "аеиоуыэюя"

# Сколько позиций согласного скелета могут различаться чередованием
# («мыслишь»/«мышление» -> скелеты «мслш»/«мшлн»: две позиции —
# «с/ш» и «ш/н»; три — уже чужие слова).
SKELETON_EDITS = 2


def _normalize_lead(phrase: str) -> str:
    """Нормализованная фраза без слов-заполнителей в начале.

    Кирпичик-связка (как у limits): «а как ты думаешь» и «как ты
    думаешь» — одна нормализованная фраза; заполнители — общие
    с вопросом автобиографии (одно правило в bio.LEAD_WORDS).
    """
    from . import bio

    return text.strip_lead(text.normalize(phrase), bio.LEAD_WORDS)


def topic(phrase: str) -> str:
    """Тема вопроса о коде: хвост после оборота / "".

    «как ты ищешь факты» -> «ищешь факты», «какой у тебя модуль
    памяти» -> «памяти». Пустая тема при узнанном обороте — сама
    тема («какие у тебя модули» — вся карта кратко). Чужая фраза —
    "" (не вопрос о коде).
    """
    normalized = _normalize_lead(phrase)
    if not normalized:
        return ""
    for prefix in CODE_PREFIXES:
        if not normalized.startswith(prefix):
            continue
        rest = normalized[len(prefix):].strip()
        words = [one for one in rest.split()
                 if one not in REST_WORDS]
        return " ".join(words)
    return ""


def asking(phrase: str) -> bool:
    """Правда ли, что фраза — вопрос о собственном коде."""
    normalized = _normalize_lead(phrase)
    if not normalized:
        return False
    return any(normalized.startswith(prefix) for prefix in CODE_PREFIXES)


def _sections(map_text: str) -> List[Tuple[str, str, List[str]]]:
    """Карточки карты кода: (файл, заголовок, строки секции).

    Заголовок карточки — строка «## <файл> — <название>»: файл
    берётся до первого тире («agi/core/memory.py»), название —
    после него («память (ОЗУ + файл)», индексируется по корню —
    «память» спросили русским словом); строки — всё до следующего
    заголовка «## » (шапка и схема зависимостей — не карточки,
    честно пропускаются). Пустой текст — пустой список.
    """
    cards: List[Tuple[str, str, List[str]]] = []
    current_file = ""
    current_title = ""
    current_lines: List[str] = []
    for line in map_text.splitlines():
        if line.startswith("## "):
            if current_file:
                cards.append((current_file, current_title, current_lines))
            head = line[3:]
            parts = head.split(" — ", 1)
            current_file = parts[0].strip()
            current_title = parts[1].strip() if len(parts) > 1 else ""
            current_lines = []
        elif current_file:
            current_lines.append(line)
    if current_file:
        cards.append((current_file, current_title, current_lines))
    return cards


def _brick_rows(section_lines: List[str]) -> List[Tuple[str, str]]:
    """Строки-кирпичики секции: (имя элемента, функция).

    Строка таблицы «| `имя()` | … | … | функция |»: имя снимается
    из обратных кавычек, функция — последняя ячейка. Шапка таблицы
    («| Функция | Вход | …») и разделитель («|---|») обратных
    кавычек не имеют — честно пропускаются.
    """
    bricks: List[Tuple[str, str]] = []
    for line in section_lines:
        if not line.startswith("|"):
            continue
        cells = [one.strip() for one in line.split("|")]
        names = [one for one in cells if one.startswith("`")]
        if not names:
            continue
        element = names[0].strip("`").strip()
        function = cells[-2].strip() if len(cells) >= 3 else ""
        if element and function:
            bricks.append((element, function))
    return bricks


def _map_text(state: AppState) -> str:
    """Текст карты кода (лениво, один раз на встречу).

    Чтение — в момент первого вопроса о коде (файл в репозитории,
    не в data/): старт не тяжелеет. Не читается — честная пустая
    строка, вызывающий покажет «карты нет».
    """
    if getattr(state, "code_map_text", None) is None:
        from ..system import files, paths

        state.code_map_text = files.read_text(paths.code_map_path()) or ""
    return state.code_map_text


def _root(word: str) -> str:
    """Корень слова с мягким знаком на конце, снятым честно.

    «памяти» -> «памят», «память» -> «память» у morph.stem: мягкий
    знак — не русское окончание, и корни формально расходятся.
    Здесь снимаем конечный «ь» с ОБЕИХ сторон сравнения — «памят»
    и «памят» совпадают; чужие корни мягкий знак не объединяет
    («тень» и «тени» — одна ветка, «кон» и «конь» — разные слова
    остаются разными: снят только ПОСЛЕДНИЙ знак, и то лишь «ь»).
    """
    # Глагольные хвосты (morph.stem их не режет): «ищешь»/«ищет»/
    # «ищут» — одна основа «ищ»; срезаем с корня не короче MIN_STEM.
    for tail in VERB_TAILS:
        if word.endswith(tail) and len(word) - len(tail) >= morph.MIN_STEM:
            return word[:len(word) - len(tail)].rstrip("ь")
    return morph.stem(word).rstrip("ь")


def _same_root(one: str, two: str) -> bool:
    """Правда ли, что корни — одна основа слова (беглые гласные).

    Равные корни после снятия «ь» — точный случай («памяти»/
    «память»). Беглая гласная и чередование согласных в основе
    («мыслишь» и «мышление» — основа «мысл/мышл», скелеты «мслш»
    и «мшлн») ловится правилом скелета: согласные скелеты равны
    по длине, начинаются одной согласной и различаются не больше
    чем в двух позициях («с/ш» и «ш/н» — чередования); короче
    4 знаков скелет не сравнивается вовсе — «кот»/«код» и «глаз»/
    «глас» остаются разными словами. Разной длины скелеты —
    разные основы («море»/«мороз» — «мр»/«мрз»): беглая гласная
    живёт в исходном слове, а в скелете её уже нет.
    """
    if one == two:
        return True
    if len(one) < morph.MIN_STEM or len(two) < morph.MIN_STEM:
        return False
    prefix = 0
    while (prefix < len(one) and prefix < len(two)
           and one[prefix] == two[prefix]):
        prefix += 1
    # Общее начало — ещё не одна основа: «память»/«памятник»
    # начинаются одинаково, но хвост длиннее суффикса — разные
    # слова. Допустимая разница хвостов — 1–2 знака («факт»/
    # «факты» — окончание «ы»). Короткие основы глаголов («ищеш»/
    # «ищет» — общее «ищ») сравниваются началом от 3 знаков.
    if prefix >= MIN_ROOT_PREFIX:
        # Хвост более длинного слова обязан начинаться с гласной:
        # «факт/факты» — хвост «ы» (окончание), «память/памятник» —
        # хвост «ник» (суффикс, уже другое слово). Разница хвостов
        # не больше 2 знаков.
        longer_tail = one[prefix:] if len(one) >= len(two) else two[prefix:]
        return (abs(len(one) - len(two)) <= 2
                and longer_tail[:1] in VOWELS)
    vowels = "аеиоуыэюя"
    skeleton_one = "".join(ch for ch in one if ch not in vowels)
    skeleton_two = "".join(ch for ch in two if ch not in vowels)
    if len(skeleton_one) != len(skeleton_two) or len(skeleton_one) < 4:
        return False
    if skeleton_one[0] != skeleton_two[0]:
        return False
    diffs = sum(1 for a, b in zip(skeleton_one, skeleton_two)
                if a != b)
    return diffs <= SKELETON_EDITS


def _match_modules(topic_words: List[str],
                  cards: List[Tuple[str, str, List[str]]]) -> List[str]:
    """Модули карты, подходящие теме вопроса: список «файл — название».

    Корень каждого слова темы ищется в имени файла (memory, triples)
    и в русском названии карточки («память (ОЗУ + файл)» — спросили
    «памяти», корни равны после снятия мягкого знака; «мыслишь»
    находит «мышление» — основа с чередованием). Тема без совпадений
    — пустой список; два совпадения честно показываются оба («факт»
    — facts.py и triples.py).
    """
    found: List[str] = []
    for name, title, _lines in cards:
        # Название без пояснений в скобках: «(ветвь мышления)» —
        # общая приписка половины карточек, тема её не ищет
        # («мыслишь» не должен находить ВСЕ ветви мышления).
        clean_title = title.split("(")[0].strip()
        stem_source = text.normalize(
            name.replace("/", " ").replace(".", " ") + " " + clean_title)
        header_roots = [_root(one) for one in stem_source.split()]
        for word in topic_words:
            stem = _root(word)
            if len(stem) < morph.MIN_STEM:
                continue
            if any(_same_root(stem, one) for one in header_roots):
                found.append(name if not clean_title
                             else "{} — {}".format(name, clean_title))
                break
    return found


def _match_bricks(topic_words: List[str],
                  cards: List[Tuple[str, str, List[str]]]) -> List[str]:
    """Кирпичики карты, подходящие теме: строки «имя — функция».

    Имя кирпичика — латиница (`fact_lookup`), тема вопроса — русские
    слова: корень темы ищется в описании функции кирпичика («ищешь»
    -> «ищет», «факты» -> «факт»), а совпавшее имя показывается
    с его дословной функцией. Строка даётся одной фразой карты —
    не пересказом.
    """
    lines: List[str] = []
    for _name, _title, section_lines in cards:
        for element, function in _brick_rows(section_lines):
            stems = [_root(one) for one in
                     text.normalize(function).split()]
            for word in topic_words:
                stem = _root(word)
                if len(stem) < morph.MIN_STEM:
                    continue
                if any(_same_root(stem, one) for one in stems):
                    lines.append("{} — {}".format(element, function))
                    break
            if len(lines) >= SHOWN_BRICKS:
                break
        if len(lines) >= SHOWN_BRICKS:
            break
    return lines


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ о собственном коде: (текст, причина, уверенность) / None.

    None — фраза не вопрос о коде (мышление идёт дальше по порядку).
    Иначе — дословные строки карты кода с источником «мой код»:
    сколько модулей и кирпичиков в карте, найденные модули темы
    и кирпичики темы. Уверенность «уверен»: ответ цитирует
    собственную карту, не выдумывает.
    """
    if not asking(phrase):
        return None
    words = topic(phrase).split()
    map_text = _map_text(state)
    if not map_text:
        return ("Мою структуру я пока не могу назвать: карта кода "
                "(docs/CODE_MAP.md) не читается. Без карты о своём "
                "устройстве я отвечать не буду — не выдумывать.",
                "карта кода недоступна", "не уверен")
    cards = [card for card in _sections(map_text) if ".py" in card[0]
             or ".bat" in card[0]]
    if not cards:
        return ("Мою структуру я пока не могу назвать: карта кода "
                "пуста.", "карта кода пуста", "не уверен")
    bricks_total = sum(len(_brick_rows(lines)) for _f, _t, lines in cards)
    lines = ["Моя структура — по моей карте кода (источник «мой код», "
             "{} модулей, {} кирпичиков):".format(len(cards),
                                                  bricks_total)]
    if words:
        modules = _match_modules(words, cards)
        bricks = _match_bricks(words, cards)
        if modules:
            shown = modules[:SHOWN_BRICKS]
            more = len(modules) - len(shown)
            lines.append("Модули про «{}»: {}{}.".format(
                " ".join(words), "; ".join(shown),
                " (и ещё {})".format(more) if more > 0 else ""))
        if bricks:
            lines.append("Кирпичики, которые этим занимаются:")
            lines.extend("— {}".format(one) for one in bricks)
        if not modules and not bricks:
            return ("В моей карте кода нет модуля про «{}» — не "
                    "выдумываю. Спросите иначе: «какой у тебя модуль "
                    "памяти», «как ты ищешь факты».".format(
                        " ".join(words)),
                    "темы нет в карте кода", "уверен")
    else:
        lines.append("Модули: {}.".format(
            ", ".join(name for name, _t, _l in cards[:SHOWN_BRICKS])))
        if len(cards) > SHOWN_BRICKS:
            lines.append("… и ещё {} модулей — спросите «какой у тебя "
                         "модуль <тема>».".format(len(cards) - SHOWN_BRICKS))
    lines.append("Источник — мой код: карта docs/CODE_MAP.md, "
                 "обновляется тем же шагом, что и код.")
    return ("\n".join(lines), "карта кода (мой код)", "уверен")
