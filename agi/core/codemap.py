# -*- coding: utf-8 -*-
"""Карта кода как данные: карточки, кирпичики и подбор по корням.

Общие кирпичики семьи вопросов о собственном коде: этап 118 (R17 —
шаг 1) открыл карту кода docs/CODE_MAP.md как ДАННЫЕ системы
(вопросы о структуре — agi/core/codemind.py), этап 119 (R17 — шаг 2)
связал умения с носителями (вопросы — agi/core/carriers.py). Здесь —
сама карта и корни: ни один вопрос не разбирается, только разбор
данных и подбор; оба ответа собираются из этих кирпичиков, один
взгляд на карту на всю семью.

Формат данных — сам docs/CODE_MAP.md, без копии в data/: карта
живёт в репозитории рядом с кодом и обновляется тем же шагом, что
и код (правило методики: изменил функцию — обнови её строку здесь
в том же шаге). Чтение ленивое и один раз на встречу (map_text):
файл читается только в момент первого вопроса о коде — старт
не тяжелее (требование 12 цели: домашние условия).

Разбор — маленькие кирпичики:

- sections(text) — карточки «модуль»: заголовки «## <файл> — …»
  и их строки до следующего заголовка (декодер секций, как у ветвей
  восприятия: свой формат — свой маленький декодер);
- brick_rows(section_lines) — строки-кирпичики таблиц «| `имя` | …»;
- root(word) / same_root(one, two) — основы слов: мягкий знак снят,
  чередование согласных ловится скелетом, суффикс с согласной —
  уже другое слово;
- match_modules / match_bricks — подбор модулей и кирпичиков теме
  по корням («память» находит memory.py по русскому названию
  карточки, «факт» находит facts.py и triples.py — честно оба,
  двух кандидатов не выбираем наугад);
- map_missing / map_empty — честные отказы без карты (один текст
  на всю семью: карта не читается или пуста — без выдумки).

Модуль — фундамент семьи (codemind и carriers стоят на нём):
ни про консоль, ни про хранение не знает; файл читается через
..system (files, paths — импорт только вниз).

Этап 146 (петля R20 — «ускорение находок», пятый оборот): живой
профиль осмысленной беседы показал — каждый вопрос о коде заново
разбирал карту ЦЕЛИКОМ (карта выросла в 10 частей, ~480 КБ: 218
карточек, 1600 кирпичиков) и заново коренил все слова всех
описаний: 14 тыс. вызовов корня на ОДИН вопрос «чем ты слышишь
мнения». Разбор карты — чистая функция её текста, поэтому разбор
кэшируется (cached_cards — по тексту карты, как индекс фактов по
версии памяти: карта не менялась — разбор живёт), а корни строк —
общим кэшем морфологии (morph.stem, тот же шаг). Карта не
поменялась между вопросами — второй вопрос о коде не читает её
заново и не разбирает: ответ тот же дословно, время — меньше.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Tuple

from . import morph, text

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .state import AppState

# Слова, которые в остатке после оборота не меняют вопрос (общие
# для вопросов о структуре и о носителях умений: «сейчас» — то же
# «как ты ищешь факты», что и без него).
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


def sections(map_text: str) -> List[Tuple[str, str, List[str]]]:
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


def brick_rows(section_lines: List[str]) -> List[Tuple[str, str]]:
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


def map_text(state: AppState) -> str:
    """Текст карты кода (лениво, один раз на встречу).

    Чтение — в момент первого вопроса о коде (файл в репозитории,
    не в data/): старт не тяжелее. Не читается — честная пустая
    строка, вызывающий покажет «карты нет».

    С этапа 141 карта живёт частями (docs/части/CODE_MAP_N.md,
    потолок 500 строк методики): части склеиваются кирпичиком
    join_parts — каждый маленький шаг читает одну часть,
    составление целого — одна строка. Прямой файл docs/CODE_MAP.md
    читается только если частей нет (запас на случай отката).
    """
    if getattr(state, "code_map_text", None) is None:
        from ..system import files, paths

        texts = [files.read_text(part) for part in paths.code_map_parts()]
        if texts:
            state.code_map_text = join_parts(texts)
        else:
            state.code_map_text = files.read_text(paths.code_map_path()) or ""
    return state.code_map_text


def join_parts(texts: List[str]) -> str:
    """Склейка частей карты в один текст (этап 141).

    У каждой части: навигатор — последняя строка «(продолжение —
    имя)» или «(конец)» с пустой строкой перед ним; в первой части
    оглавление частей — строки «Карта разбита…» и «- docs/части/…».
    Склейка убирает служебные строки и соединяет тексты пустой
    строкой, восстанавливая исходный markdown (эквивалентность
    доказана дословной сверкой склейки с прежним цельным файлом —
    тот же текст, строка в строку).
    """
    glued: List[str] = []
    for index, text in enumerate(texts):
        lines = text.rstrip("\n").split("\n")
        # навигатор в хвосте (и пустая строка перед ним)
        while lines and (lines[-1].startswith("(продолжение")
                        or lines[-1].startswith("(конец)")
                        or lines[-1] == ""):
            lines = lines[:-1]
        # оглавление частей — только в первой
        if index == 0:
            start = next((i for i, line in enumerate(lines)
                          if line.startswith("Карта разбита")), None)
            if start is not None:
                end = start
                while end < len(lines) and (
                        lines[end].startswith("Карта разбита")
                        or lines[end].startswith("- docs/части/")):
                    end += 1
                cut = start
                while cut > 0 and lines[cut - 1] == "":
                    cut -= 1
                lines = lines[:cut] + [""] + lines[end:]
        if glued and glued[-1] != "":
            glued.append("")
        glued.extend(lines)
    return "\n".join(glued) + "\n"


def root(word: str) -> str:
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


def same_root(one: str, two: str) -> bool:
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


# Кэш разбора карты: текст карты -> (карточки, корни). Разбор — чистая
# функция текста (этап 146, петля R20 — «ускорение находок»): карта
# не менялась между вопросами — разбор живёт, второй вопрос о коде
# не парсит 480 КБ заново. Один вход (последний текст) — карта одна
# на встречу, чужих текстов в живом пути не бывает; проверки зовут
# cached_cards с малыми текстами напрямую.
_CACHED_MAP: List = [None, None]

# Одна разобранная карточка: (имя файла, чистое название, корни
# заголовка, кирпичики [(имя, функция, корни функции), …]).
# Корни считаются один раз при разборе — каждый вопрос о коде
# раньше коренил все описания заново (16 тыс. вызовов корня
# на вопрос, живой профиль этапа 146).
Card = Tuple[str, str, List[str], List[Tuple[str, str, List[str]]]]


def cached_cards(map_source: str,
                 wanted: bool = True) -> List[Card]:
    """Разбор карты с кэшем: карточки с готовыми корнями.

    Чистая функция текста карты, как индекс фактов — производная
    памяти (этап 136): карточки и корни строятся тем же порядком,
    что и прежний разбор на каждый вопрос (sections -> brick_rows ->
    root), поэтому подбор совпадает с прежним дословно. Карта та же
    (последний разобранный текст) — готовый разбор возвращается
    сразу. wanted=False — форсировать разбор без кэша (проверки
    эквивалентности: кэш обязан равняться свежему разбору).
    """
    if wanted and _CACHED_MAP[0] == map_source:
        return _CACHED_MAP[1]
    cards: List[Card] = []
    for name, title, section_lines in sections(map_source):
        clean_title = title.split("(")[0].strip()
        stem_source = text.normalize(
            name.replace("/", " ").replace(".", " ") + " " + clean_title)
        header_roots = [root(one) for one in stem_source.split()]
        bricks = [(element, function,
                   [root(one) for one in text.normalize(function).split()])
                  for element, function in brick_rows(section_lines)]
        cards.append((name, clean_title, header_roots, bricks))
    _CACHED_MAP[0] = map_source
    _CACHED_MAP[1] = cards
    return cards


def topic_stems(topic_words: List[str]) -> List[str]:
    """Корни слов темы — один раз на вопрос (этап 148, петля R20).

    Чистая функция слов темы: прежние match_modules / match_bricks
    считали корень СЛОВА ВОПРОСА внутри цикла по карточкам — 218
    карточек × каждое слово = десятки тысяч пересчётов на вопрос
    (44 тыс. вызовов root на живом круге, найдено указателем петли
    — slowmap.pointer назвал ветвь «мышление», профиль нашёл
    виновника внутри). Корни считаются до циклов, короткие (короче
    MIN_STEM) отбрасываются — как прежде, внутри цикла.
    """
    return [stem for stem in (root(one) for one in topic_words)
            if len(stem) >= morph.MIN_STEM]


def match_modules(topic_words: List[str],
                  cards: List[Tuple[str, str, List[str]]]) -> List[str]:
    """Модули карты, подходящие теме вопроса: список «файл — название».

    Корень каждого слова темы ищется в имени файла (memory, triples)
    и в русском названии карточки («память (ОЗУ + файл)» — спросили
    «памяти», корни равны после снятия мягкого знака; «мыслишь»
    находит «мышление» — основа с чередованием). Тема без совпадений
    — пустой список; два совпадения честно показываются оба («факт»
    — facts.py и triples.py).
    Этап 146: карточки приходят из cached_cards с готовыми корнями
    — корень заголовка не пересчитывается на каждый вопрос; старый
    вызов с карточками sections(...) тоже работает (корни считаются
    на месте, разбор тот же). Этап 148 (петля R20 — оборот
    по указателю): корни слов темы считаются ОДИН РАЗ на вопрос
    (topic_stems) — не пересчитываются в цикле по карточкам;
    совпадение то же дословно (any по тем же парам корней).
    """
    stems = topic_stems(topic_words)
    found: List[str] = []
    for card in cards:
        if len(card) == 4:  # разобранная карточка cached_cards
            name, clean_title, header_roots = card[0], card[1], card[2]
        else:               # прежний формат (имя, название, строки)
            name, title = card[0], card[1]
            clean_title = title.split("(")[0].strip()
            stem_source = text.normalize(
                name.replace("/", " ").replace(".", " ") + " " + clean_title)
            header_roots = [root(one) for one in stem_source.split()]
        if any(same_root(stem, one) for stem in stems
               for one in header_roots):
            found.append(name if not clean_title
                         else "{} — {}".format(name, clean_title))
    return found


def match_bricks(topic_words: List[str],
                 cards: List[Tuple[str, str, List[str]]]) -> List[str]:
    """Кирпичики карты, подходящие теме: строки «имя — функция».

    Имя кирпичика — латиница (`fact_lookup`), тема вопроса — русские
    слова: корень темы ищется в описании функции кирпичика («ищешь»
    -> «ищет», «факты» -> «факт»), а совпавшее имя показывается
    с его дословной функцией. Строка даётся одной фразой карты —
    не пересказом. Этап 146: корни описаний приходят готовыми
    из cached_cards — не пересчитываются на каждый вопрос.
    Этап 148 (петля R20 — оборот по указателю): корни слов темы
    считаются ОДИН РАЗ на вопрос (topic_stems), не в цикле по
    строкам кирпичиков; совпадение то же дословно (any по тем же
    парам корней, потолок показа прежний).
    """
    stems = topic_stems(topic_words)
    lines: List[str] = []
    for card in cards:
        section_lines = card[2] if len(card) == 3 else None
        rows = (brick_rows(section_lines) if section_lines is not None
                else [(element, function, stems_row)
                      for element, function, stems_row in card[3]])
        for row in rows:
            if len(row) == 3:  # разобранный кирпичик с корнями
                element, function, row_stems = row
            else:              # прежний формат (имя, функция)
                element, function = row
                row_stems = [root(one) for one in
                             text.normalize(function).split()]
            if any(same_root(stem, one) for stem in stems
                   for one in row_stems):
                lines.append("{} — {}".format(element, function))
            if len(lines) >= SHOWN_BRICKS:
                break
        if len(lines) >= SHOWN_BRICKS:
            break
    return lines


def map_missing() -> Tuple[str, str, str]:
    """Честный отказ без карты: (текст, причина, уверенность).

    Один кирпичик на всю семью вопросов о коде — о структуре
    (codemind.reply) и о носителе умения (carriers.tool_reply):
    карта не читается — честно об этом, без выдумки.
    """
    return ("Мою структуру я пока не могу назвать: карта кода "
            "(docs/CODE_MAP.md) не читается. Без карты о своём "
            "устройстве я отвечать не буду — не выдумывать.",
            "карта кода недоступна", "не уверен")


def map_empty() -> Tuple[str, str, str]:
    """Честный отказ по пустой карте: карта есть, карточек в ней нет."""
    return ("Мою структуру я пока не могу назвать: карта кода "
            "пуста.", "карта кода пуста", "не уверен")
