# -*- coding: utf-8 -*-
"""Карта незнания: что я знаю о том, чего не знаю (этап 92, ступень R9 — шаг 1).

Ступень R9 (docs/Лестница AGI.md, этаж 3 «Автономия»): система знает,
чего она не знает, — структурированная карта собственного незнания.
До этой ступени незнание было разбросано по ветвям: слепые зоны живут
в data/gaps.json (Gaps), слова без фактов молчат в памяти, картинки
без класса — в альбоме, видео и звук без имён — в своих библиотеках.
Этот модуль — первый контур самопознания этажа: он собирает незнание
ОДНИМ взглядом из всех источников и отвечает на вопрос «чего ты не
знаешь» честной картой по разделам.

Правила честности (все — наследие проекта, здесь применены к незнанию):

- карта НЕ выдумывает: каждый пробел — из настоящих данных (зона
  спрашивалась, слово встречалось во фразах зон, картинка смотрелась,
  видео/звук воспринимались); источник пробела назван в каждом разделе;
- стоп-слова и короткие слова не считаются незнанием (wordfacts.
  _key_words — тот же отбор, что у знакомых слов и тем разговора):
  «что» не бывает пробелом;
- слова-кандидаты незнания собираются честно: слово из фразы слепой
  зоны, про которое в памяти нет факта — это НАСТОЯЩИЙ пробел (его
  спрашивали, а ответа нет); слово со фактом — не пробел, даже если
  фраза целиком остаётся зоной;
- пробелы не дублируются: одно слово собирается из всех зон один раз
  (счётчик показывает, сколько зон о нём спрашивают);
- потолки на каждый раздел (SHOWN_*): карта читается человеком,
  длинные списки честно считаются числом, а не печатаются целиком;
- пустая карта — честная: «на всё, что мне говорили, я отвечал».

Разделы карты:

- слепые зоны (Gaps.top) — фразы без ответа, самые спрашиваемые
  первыми (это уже умеет «чему научиться» — карта ссылается на него);
- слова без фактов — осмысленные слова фраз зон, про которых в памяти
  нет знания: ядро R9 («какие слова без фактов» из сценария ступени);
  этап 151 (профили понятий): пробел снабжается ближайшим знакомым
  соседом по ассоциативному полю — «рядом встречалось X, про него
  знаю» — карта незнания видит смысл, а не только строки;
- тройки без продолжения — «X — это — Y», про чей Y нет факта:
  знание есть, продолжения нет (вторая половина ядра R9, этап 95);
- картинки без класса — увиденные, но не названные (альбом минус
  классы, visionmind.classes);
- видео без имён сцен — воспринятые, но без названных картинок;
- звук — воспринятые звуки без имён (имя файла не называет событий).

Вопрос узнаётся по оборотам ASK_PREFIXES («чего ты не знаешь», «что
ты не знаешь», «в чём ты не уверен») — без ключевых слов обучения:
это вопрос О СЕБЕ, как «что ты умеешь», а не команда. Мышление зовёт
карту раньше сводки о слове (это вопрос о всём незнании, не об одном
слове — сводка его не поглотит) и раньше знакомых слов.

Модуль — ветвь мышления (как wordsummary): знает только ядро (память,
зоны, альбом, видеотека, аудиотека) и текст. Ни про консоль, ни про
хранение (данные собираются через AppState, пути — дело состояния).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import fieldprofile, text, triples, visionmind
from .state import AppState

# Обороты вопроса о незнании: «чего ты не знаешь» -> карта незнания.
# «в чём ты не уверен» — тоже о незнании: уверенность кончается там,
# где начинается пробел. Обороты длинные и точные — случайная фраза
# картой не становится.
ASK_PREFIXES = (
    "чего ты не знаешь",
    "что ты не знаешь",
    "в чём ты не уверен",
    "в чем ты не уверен",
)

# Сколько слепых зон показывать в карте: длинные списки утомляют,
# остальные честно считаются числом.
SHOWN_ZONES = 5

# Сколько слов без фактов показывать в карте (по числу спрашиваний).
SHOWN_WORDS = 5

# Сколько неназванных картинок и видео показывать (для полноты взгляда
# достаточно короткого списка с числом).
SHOWN_ITEMS = 3

# Сколько троек-примеров показывать в группе продолжений: сами группы
# считаются числом (потолок показа, не данных).
SHOWN_TRIPLES = 2

# Максимальная длина фразы зоны для карты: длинные фразы целиком
# не читаются, но слово из них — честный пробел (сбор слов не
# ограничен этим потолком, только показ фраз).
_MAX_ZONE_SHOWN = 40


def asks(phrase: str) -> bool:
    """Правда ли, что фраза — вопрос о собственном незнании.

    Узнаётся по началу оборота (целыми словами, как question-обороты
    фактов): «чего ты не знаешь?», «а что ты не знаешь» — карта;
    «что ты не знаешь про кофе» — тоже карта (слово после оборота
    не мешает: незнание перечисляется целиком, фильтр по слову —
    дело будущих шагов ступени). Пустая фраза и обрывок оборота —
    не вопрос.
    """
    normalized = text.normalize(phrase)
    if not normalized:
        return False
    for prefix in ASK_PREFIXES:
        if normalized == prefix or normalized.startswith(prefix + " "):
            return True
    return False


def _key_words(phrase: str) -> List[str]:
    """Осмысленные слова фразы: стоп-слова и короткие не считаются.

    Тот же отбор, что у знакомых слов (wordfacts._key_words): слово
    короче MIN_WORD_LEN и вопросные обороты пробелом не бывают —
    «что такое X» даёт слово «X», а не «что» и «такое».
    """
    from .wordfacts import _key_words as words_of

    return words_of(phrase)


def unknown_words(state: AppState, limit: int = 0) -> List[Tuple[str, int]]:
    """Слова без фактов из фраз слепых зон: [(слово, спросили зон)].

    Ядро R9: «какие слова без фактов». Слово честно пробел, если:
    оно осмысленное (не стоп-слово и не короткое), встречается во фразе
    слепой зоны (значит, о нём спрашивали), и в памяти нет факта ни
    в одной форме (пара или тройка — triples.word_fact, единый взгляд).
    Слово, чей вывод отвергнут (контрпример), тоже пробел — факт
    не появился. Счётчик — сколько зон несут слово (порядок — от
    спрашиваемых слов к редким, при равенстве — алфавит: устойчиво
    от запуска к запуску). limit > 0 — потолок списка; 0 — все слова
    (так пользуются проверки).
    """
    counts: dict = {}
    for zone, _count in state.gaps.items():
        for word in _key_words(zone):
            if triples.word_fact(state.memory, word) is not None:
                continue  # у слова есть факт — не пробел
            counts[word] = counts.get(word, 0) + 1
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    if limit > 0:
        return ordered[:limit]
    return ordered


def _zone_lines(state: AppState) -> List[str]:
    """Строки раздела зон: «— фраза (спрашивали N раз)» + число остальных."""
    top = state.gaps.top(SHOWN_ZONES)
    lines = []
    for phrase, count in top:
        shown = phrase if len(phrase) <= _MAX_ZONE_SHOWN else phrase[:_MAX_ZONE_SHOWN] + "…"
        times = _times_word(count)
        lines.append("— {} (спрашивали {})".format(shown, times))
    rest = state.gaps.count() - len(top)
    if rest > 0:
        lines.append("…и ещё {} (весь список — «чему научиться»)."
                     .format(rest))
    return lines


def _times_word(count: int) -> str:
    """Слово «раз» в нужной форме: 1 раз, 2 раза, 5 раз (как learn).

    Тот же кирпичик русской грамматики, что у текстов самообучения
    (console/learn._times_word) — здесь своя копия: ядро не импортирует
    консоль (правило слоёв), а тексты карты — дело ветви.
    """
    if count % 100 in (11, 12, 13, 14):
        return "{} раз".format(count)
    if count % 10 == 1:
        return "{} раз".format(count)
    if 2 <= count % 10 <= 4:
        return "{} раза".format(count)
    return "{} раз".format(count)


def _word_lines(state: AppState) -> List[str]:
    """Строки раздела слов без фактов: «— слово (спрашивали в N зонах)».

    Этап 151 (профили понятий, шаг 2 столпа): пробел без факта
    снабжается ближайшим ЗНАКОМЫМ соседом по ассоциативному полю —
    «рядом встречалось „X“, про него знаю: X = …»: карта показывает,
    через какое уже имеющееся знание пробел можно закрыть (похожесть
    по смыслу, не по строкам — fieldprofile.known_neighbours, один
    сосед на пробел, чтобы карта читалась). Соседа нет — строка
    прежняя до буквы: карта не выдумывает соседей.
    """
    found = unknown_words(state, SHOWN_WORDS)
    lines = []
    for word, count in found:
        zones_word = "зоне" if count == 1 else "зонах"
        known = fieldprofile.known_neighbours(state, word, limit=1)
        if known:
            other, _weight, value = known[0]
            lines.append("— «{}» (спрашивали в {} {}); рядом встречалось "
                         "«{}», про него знаю: {} = {}".format(
                             word, count, zones_word, other, other, value))
        else:
            lines.append("— «{}» (спрашивали в {} {})".format(
                word, count, zones_word))
    rest = len(unknown_words(state)) - len(found)
    if rest > 0:
        lines.append("…и ещё {}.".format(rest))
    return lines


def dead_ends(state: AppState, limit: int = 0
             ) -> List[Tuple[str, int, List[str]]]:
    """Тройки без продолжения: [(Y, сколько троек, примеры-тройки)].

    Вторая половина ядра R9 («какие тройки без продолжения»,
    docs/Лестница AGI.md): тройка «X — это — Y» честно обрывается,
    если ни одно осмысленное слово Y не имеет факта — знание есть
    («москва это город»), а продолжения знания нет (про «город» —
    ничего). Продолжение — тот же смысл, что у цепочек (chain.follow
    по словам значения): любое слово Y со фактом продолжает тройку,
    и пробелом она быть перестаёт. Пробелы не дублируются: группы —
    по значению Y (одно значение — одна строка), сколько троек ведут
    к нему — честным числом. Порядок устойчив: от многотройных
    к одиночным, при равенстве — алфавит. limit > 0 — потолок списка;
    0 — все группы (так пользуются проверки). Форма примеров —
    «X это Y» (как линия факта в сводке о слове).
    """
    groups: dict = {}
    for x, y, _value, _kind in triples.items(state.memory):
        words = _key_words(y)
        if not words:
            continue  # в Y нет осмысленного слова — учить нечему
        if any(triples.word_fact(state.memory, word) is not None
               for word in words):
            continue  # слово Y со фактом — продолжение есть
        count, examples = groups.get(y, (0, []))
        examples.append("{} это {}".format(x, y))
        groups[y] = (count + 1, examples)
    ordered = sorted(groups.items(),
                     key=lambda item: (-item[1][0], item[0]))
    found = [(y, count, examples) for y, (count, examples) in ordered]
    if limit > 0:
        return found[:limit]
    return found


def _dead_end_lines(state: AppState) -> List[str]:
    """Строки раздела троек без продолжения: примеры с честным числом."""
    found = dead_ends(state, SHOWN_ITEMS)
    lines: List[str] = []
    for y, count, examples in found:
        shown = examples[:SHOWN_TRIPLES]
        parts = ["«{}»".format(line) for line in shown]
        if len(examples) > len(shown):
            parts.append("и ещё {}".format(len(examples) - len(shown)))
        word = "тройка" if count == 1 else "тройки"
        lines.append("— «{}» ({} {}: {})".format(y, count, word,
                                                 ", ".join(parts)))
    rest = len(dead_ends(state)) - len(found)
    if rest > 0:
        lines.append("…и ещё {}.".format(rest))
    return lines


def _unnamed_images(state: AppState) -> List[str]:
    """Имена неназванных картинок: увидены, но класс не назван."""
    named = set()
    for members in visionmind.classes(state).values():
        named.update(members)
    return [name for name in state.album.names() if name not in named]


def _image_lines(state: AppState) -> List[str]:
    """Строки раздела картинок без класса."""
    unnamed = _unnamed_images(state)
    if not unnamed:
        return []
    lines = ["— {}: {}".format(
        len(unnamed),
        ", ".join("«{}»".format(name) for name in unnamed[:SHOWN_ITEMS]))]
    if len(unnamed) > SHOWN_ITEMS:
        lines.append("  …и ещё {}.".format(len(unnamed) - SHOWN_ITEMS))
    return lines


def _video_lines(state: AppState) -> List[str]:
    """Строки раздела видео без названных сцен.

    Видео честно пробел, только если названных классов нет вовсе:
    сцены называются по похожести на названные картинки (этап 86),
    и без единого названного класса ни одна сцена имени не получит.
    """
    if not state.videolib.names():
        return []
    if visionmind.classes(state):
        return []
    lines = ["— {}: {} (сцены без имён: нет названных картинок)".format(
        len(state.videolib.names()),
        ", ".join("«{}»".format(name)
                  for name in state.videolib.names()[:SHOWN_ITEMS]))]
    if len(state.videolib.names()) > SHOWN_ITEMS:
        lines.append("  …и ещё {}.".format(
            len(state.videolib.names()) - SHOWN_ITEMS))
    return lines


def _sound_lines(state: AppState) -> List[str]:
    """Строки раздела звука: услышанные файлы с событиями без имён.

    Звук честно пробел, если его отрезки не названы: имена событий
    звука пока не выучиваются (отрезки честно безымянны — этап 88),
    поэтому каждое услышанное имя — пробел карты. Список короткий
    с числом.
    """
    names = state.soundlib.names()
    if not names:
        return []
    lines = ["— {}: {}".format(
        len(names),
        ", ".join("«{}»".format(name) for name in names[:SHOWN_ITEMS]))]
    if len(names) > SHOWN_ITEMS:
        lines.append("  …и ещё {}.".format(len(names) - SHOWN_ITEMS))
    return lines


def map_lines(state: AppState) -> List[str]:
    """Строки карты незнания по разделам (без заголовка).

    Разделы идут от спрашиваемого к периферийному: зоны (о них
    спрашивали прямо), слова без фактов (ядро R9), тройки без
    продолжения (знание без продолжения знания, этап 95), картинки
    без класса, видео, звук. Пустые разделы не печатаются — карта
    честная: пустой раздел = знания нет и пробела нет. Этап 94
    (R9 — шаг 2): над разделами — самый ценный пробел с мерой
    (unknownvalue.top_lines: незнание ранжировано, а не только
    перечислено).
    """
    from . import unknownvalue

    lines: List[str] = []
    valuable = unknownvalue.top_lines(state)
    if valuable:
        lines += valuable
    if state.gaps.count() > 0:
        lines.append("Слепые зоны ({}):".format(state.gaps.count()))
        lines += _zone_lines(state)
    words = _word_lines(state)
    if words:
        lines.append("Слова, про которых у меня нет фактов:")
        lines += words
    dead = _dead_end_lines(state)
    if dead:
        lines.append("Тройки без продолжения (знаю «X — это — Y», "
                     "а про Y — ничего):")
        lines += dead
    images = _image_lines(state)
    if images:
        lines.append("Картинки без класса (увидел, но не назван):")
        lines += images
    videos = _video_lines(state)
    if videos:
        lines.append("Видео без названных сцен:")
        lines += videos
    sounds = _sound_lines(state)
    if sounds:
        lines.append("Звук: услышал, но события не названы:")
        lines += sounds
    return lines


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ-карта незнания: (текст, причина, уверенность) / None.

    None — фраза не вопрос о незнании (asks): мышление продолжает
    обычный порядок. Иначе — честная карта по разделам; пустая карта
    (ни зон, ни слов, ни опыта) — честное «на всё отвечал» (карта
    не выдумывает пробелов). Причина называет источники карты для
    «почему»; уверенность «уверен»: карта — прямые данные о себе,
    а не вывод.
    """
    if not asks(phrase):
        return None
    lines = map_lines(state)
    if not lines:
        return ("На всё, что мне говорили, я находил ответ — пробелов "
                "пока не накопилось.",
                "карта незнания (пуста — все вопросы отвечались)",
                "уверен")
    head = "Чего я не знаю — карта моего незнания:"
    sources = []
    from . import unknownvalue
    if unknownvalue.best(state) is not None:
        sources.append("самый ценный")
    if state.gaps.count() > 0:
        sources.append("зоны")
    if unknown_words(state):
        sources.append("слова без фактов")
    if dead_ends(state):
        sources.append("тройки без продолжения")
    if _unnamed_images(state):
        sources.append("картинки без класса")
    if _video_lines(state):
        sources.append("видео без имён")
    if _sound_lines(state):
        sources.append("звук без имён")
    reason = "карта незнания ({})".format(" + ".join(sources))
    return "\n".join([head] + lines), reason, "уверен"