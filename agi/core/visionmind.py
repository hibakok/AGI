# -*- coding: utf-8 -*-
"""Мышление о картинах: классы, близость, «что ты видел» — этапы 74+77, R7.

Единое восприятие (требование цели 5): вопрос о картинке — вопрос ТОГО
ЖЕ мышления, что «что такое столица». Этот модуль — мост между альбомом
признаков (perception/album.py) и знанием (memory): мышление спрашивает
альбом «как выглядит имя» и память «что сказано про имя», ответ строит
по общим правилам честности.

Как картинки получают классы (обучение — только скармливанием данных,
требование 2): человек называет картинку обычной фразой в разговоре —
«кот1 это кот» (выслушивание этапа 57 пишет тройку, класс картинки —
значение тройки об её имени). Никаких команд и режимов: имя картинки —
обычный субъект знания, класс — обычное значение. Никакого особого
пути записи у зрения нет — потому он и единый.

Три вопроса ветви (все — свободная речь):

- «что на картинке кот3» (вопрос с маркером и именем картинки из
  альбома): класс назван — ответ им с источником знания; не назван —
  классификация: ближайший по признакам класс с честной уверенностью
  по силе похожести («вывод по похожести, не факт» — зона живёт,
  пока человек не назовёт сам);
- «что ты видел про кот» — опыт глазами: картинки названного класса
  с источником «из изображений»;
- «что ты видел» — сколько всего видел и какие классы знает; видео —
  тоже увиденное, называются рядом (этап 89, R8 — шаг 5а: единый
  взгляд на опыт глаз — картинки и время).

Правила честности:

- классификация — вывод, не факт: «скорее уверен» только при сильной
  близости И достаточном числе названных примеров класса (MIN_EXAMPLES
  = 2 — как MIN_PEERS у аналогии: один пример — совпадение), иначе
  «не уверен»; уверенность по силе признаков — так сценарий R7
  и требует;
- меньше двух классов — честное «не с чем сравнивать» (один класс
  узнает всё, что угодно — это не зрение);
- вопроса нет — ветвь молчит: фраза без маркера вопроса («кот1
  красивая») — не вопрос, фраза без имени картинки — не про зрение;
- источник назван точно: класс из памяти — вид знания назван
  (разговор, файл, вывод), класс по близости — «вывод по похожести».

Модуль — ветвь мышления (как stated.py): знает perception (album,
features), factkind, morph, roleparse, text, triples и AppState;
ни про консоль, ни про хранение. Вызывается мышлением после
выслушивания (mind._single_answer): назвали картинку — знание
написано, потом вопрос о ней.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..perception import features
from . import embedvision, factkind, morph, roleparse, text, triples
from .visiontalk import (  # гигиена этапа 218: тексты — свой модуль
    classify_reply as _classify_reply, kind_confidence as _kind_confidence,
    kind_source as _kind_source, named_reply as _named_reply,
    seen_reply as _seen_reply)  # noqa: F401 — переэкспорт, имена прежние
from .passage import plural
from .state import AppState

# Близость признаков, достаточная для «скорее уверен» (сильная
# похожесть): хуже — честное «не уверен». Одна близость на всю ветвь:
# ответ и «почему» не расходятся.
STRONG_ALIKE = 0.2

# Сколько названных примеров класса достаточно, чтобы близость вообще
# имела право отвечать «скорее уверен» (этап 77, ступень R7 — шаг 4:
# уверенность классификации честнее). Один пример — совпадение, два —
# закономерность: тот же порог, что MIN_PEERS у вывода по аналогии
# (core/analogy.py) — одна честность на всё обобщение, словом
# или картинкой.
MIN_EXAMPLES = 2

# Обороты вопроса об увиденном: «что ты видел про кот» — класс;
# «что ты видел» — всё зрение целиком. Распознаются по началу
# нормализованной фразы (как SUMMARY_PREFIXES у сводки слова).
SEEN_PREFIXES = (
    "что ты видел про",
    "что ты видел о",
    "что ты видел",
)


def spoken_forms(name: str) -> List[str]:
    """Устные формы имени картинки: «кот1.ppm» -> «кот1 ppm», «кот1».

    Человек говорит имя, как видит его в отчёте: с суффиксом («кот1.ppm
    это кот») или коротко («кот1 это кот») — обе формы ведут к одной
    картинке. Порядок: полная форма (точнее) раньше корня. Пустых
    и повторов нет.
    """
    full = text.normalize(name)
    forms: List[str] = []
    if full:
        forms.append(full)
    stem = text.normalize(Path(name).stem)
    if stem and stem not in forms:
        forms.append(stem)
    return forms


def image_class(state: AppState, name: str) -> Optional[str]:
    """Класс картинки из памяти: значение знания о её устном имени / None.

    Единый взгляд на знание (triples.word_fact): пара «кот1 = кот»
    и тройка «кот1 это кот» — один класс. Прямая пара главнее —
    правило word_fact, здесь только зовём. Ни одного знания об имени
    (полной и короткой форме) — None: класс не назван.
    """
    for form in spoken_forms(name):
        value = triples.word_fact(state.memory, form)
        if value is not None:
            return value
    return None


def classes(state: AppState) -> Dict[str, List[str]]:
    """Классы названных картинок: «класс -> имена картинок».

    Обходит альбом и спрашивает память о каждом имени: класс назван —
    картинка класса. Неназванные картинки в карту не попадают —
    их дело классификация, а не список. Публичный кирпичик ветви
    зрения (этап 86, R8 — шаг 2): им пользуется и мышление о видео
    (cinemind) — классы одни на всё зрение, картинки и сцены.
    """
    result: Dict[str, List[str]] = {}
    for name in state.album.names():
        kind = image_class(state, name)
        if kind is not None:
            result.setdefault(kind, []).append(name)
    return result


def about(state: AppState, word: str) -> Optional[str]:
    """Картинки о слове для карты знания: «картинки: «море1.ppm»,
    «море2.ppm» (2)» / None (картинок о слове нет).

    Публичный кирпичик ветви (этап 90, R8 — шаг 5б): карта знания
    о слове («что ты знаешь про море», wordsummary) показывает
    и опыт глазами — картинки, чей класс — названное слово
    (то же узнавание класса, что у «что ты видел про кот»:
    точное имя или форма одного слова). Класс не назван — пусто:
    неназванные картинки — дело классификации, а не карты.
    """
    known = classes(state)
    if not known:
        return None
    found = class_word_match(word, known)
    if found is None:
        return None
    members = known[found]
    return "картинки: {} ({})".format(
        ", ".join("«{}»".format(one) for one in members), len(members))


def _referenced(words: List[str], state: AppState) -> Optional[str]:
    """Имя картинки, названной во фразе: слово или два подряд / None.

    Ищет устные формы альбома среди слов фразы (полная форма «кот1 ppm»
    — два слова подряд, короткая «кот1» — одно). Две картинки с одним
    именем-корнем («кот1.ppm» и «кот1.bmp») — берётся первая по альбому:
    честный предел совпадающих имён, выдумывать различие не будем.
    """
    names: Dict[str, str] = {}
    for name in state.album.names():
        for form in spoken_forms(name):
            names.setdefault(form, name)
    for index, word in enumerate(words):
        if word in names:
            return names[word]
        if index + 1 < len(words):
            pair = word + " " + words[index + 1]
            if pair in names:
                return names[pair]
    return None


def class_word_match(word: str, classes: Dict[str, List[str]]) -> Optional[str]:
    """Класс по слову вопроса: точное имя или форма одного слова.

    «что ты видел про кот» — класс «кот»; «про кота» — та же форма
    корнем (morph.alike — тот же кирпичик, что у форм фактов).
    Многословные классы узнаются только точно: корень фразы из
    нескольких слов — гадание, честнее молчание. Публичный
    кирпичик (этап 154): одно правило узнавания класса на всё
    зрение и смысл — crossmodal узнаёт классы-ассоциаты тем же
    правилом, что и прямой вопрос.
    """
    if word in classes:
        return word
    for kind in classes:
        if " " not in kind and morph.alike(word, kind.split()[0]):
            return kind
    return None


def _pair(state: AppState, name: str) -> Optional[Tuple[List[float], Optional[List[float]]]]:
    """Признаки картинки из альбома: (цвет, форма | None) / None.

    Этап 76 (признаки формы): альбом хранит плоский вектор «цвет
    + форма»; СТАРАЯ запись этапов 74–75 — только цвет — форма
    честно None (выдумывать её по цвету нельзя). Пикселей картинка
    в альбоме не хранит — признаки уже посчитаны при просмотре.
    """
    full = state.album.features(name)
    if full is None:
        return None
    color = full[:features.SIZE]
    form = full[features.SIZE:] if len(full) > features.SIZE else None
    return color, form


def _alike_line(one: Tuple[List[float], Optional[List[float]]],
                other: Tuple[List[float], Optional[List[float]]]) -> float:
    """Близость двух картинок по признакам (0 — одинаковы, 1 — чужие).

    Цвет и форма весят поровну (features.distance): красный круг
    и красный квадрат различаются только формой, красный круг
    и синий круг — только цветом. Формы нет у старой записи (None) —
    честная мера одного цвета, не выдуманная форма.
    """
    one_color, one_form = one
    other_color, other_form = other
    return features.distance(one_color, other_color, one_form, other_form)


def nearest_vector(state: AppState, vector: List[float],
                   classes: Dict[str, List[str]]
                   ) -> Optional[Tuple[float, str, str]]:
    """Ближайший класс вектора признаков: (близость, класс, имя) / None.

    Публичный кирпичик ветви зрения (этап 86, R8 — шаг 2): вектор —
    плоские признаки «цвет + форма» (как запись альбома); мышление
    о видео сравнивает так кадры-представители сцен с названными
    картинками — одна мера на всё зрение. Двух классов нет — None
    (одного мало: он узнает что угодно).
    """
    if len(classes) < 2:
        return None
    one = (vector[:features.SIZE], vector[features.SIZE:])
    best: Optional[Tuple[float, str, str]] = None
    for kind, members in classes.items():
        for member in members:
            other = _pair(state, member)
            if other is None:
                continue  # признаков нет — не сосед (потолок альбома)
            alike = _alike_line(one, other)
            if best is None or alike < best[0]:
                best = (alike, kind, member)
    return best


def class_key(state: AppState, name: str) -> Optional[str]:
    """Ключ памяти, хранящий класс картинки (для вида знания) / None."""
    for form in spoken_forms(name):
        for key, _value in state.memory.items():
            if text.normalize(key) == form:
                return key
            sides = triples.parse(key, state.memory.get_fact(key))
            if sides is not None and sides[0] == form:
                return key
    return None


def nearest_name(state: AppState, name: str,
             classes: Dict[str, List[str]]
             ) -> Optional[Tuple[float, str, str]]:
    """Ближайший класс картинки: (близость, класс, имя соседа) / None.

    Перебирает названные картинки всех классов и выбирает самую
    близкую по признакам (цвет + форма, этап 76); класс этой картинки
    и есть ответ. Кирпичик собран из общих: признаки картинки из альбома
    + nearest_vector (одна логика сравнения на всё зрение).
    """
    vector = state.album.features(name)
    if vector is None:
        return None
    return nearest_vector(state, vector, classes)


def _seen_question(phrase: str) -> Optional[str]:
    """Вопрос об увиденном из фразы: слово класса / пусто / None.

    «что ты видел про кот» -> «кот»; «что ты видел» -> «» (весь опыт);
    чужая фраза -> None (не вопрос об увиденном — мышление идёт
    дальше). Распознаётся по началу нормализованной фразы, как
    обороты сводки слова (wordsummary.SUMMARY_PREFIXES).
    """
    normalized = text.normalize(phrase)
    for prefix in SEEN_PREFIXES:
        if normalized == prefix:
            return ""
        if normalized.startswith(prefix + " "):
            return normalized[len(prefix) + 1:].strip()
    return None


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ зрением на фразу: (текст, причина, уверенность) / None.

    Порядок ветви: вопрос о КОНКРЕТНОЙ картинке (фраза называет имя
    из альбома и содержит маркер вопроса) раньше вопроса об увиденном
    — «что ты видел на картинке кот3» спрашивает картинку, а не список.
    Вопрос об увиденном («что ты видел …») узнаётся оборотом. Ни имени,
    ни оборота — None: фраза не про зрение, мышление продолжает
    обычный порядок источников. Фраза с именем без маркера вопроса
    («кот1 красивая») — не вопрос: зрение молчит, это дело речи.

    ЭТАП 423 (рана красного CI, замер — батарея этапа 74): фраза-
    ОПРЕДЕЛЕНИЕ («собака2.bmp это собака» — имя картинки, «это»
    из FILLERS попало в маркеры) — НЕ вопрос зрения: выслушивание
    обязано услышать её именем, а роутер (этап 254) честно топит
    ветвь выслушивания после ROUTE_MIN ответов «скорее уверен»
    (факты разговора никогда не «уверен») — и зрение ЗАБИРАЛО
    определение классификацией (близость 99% к первой картинки
    класса). Ворота — ПРЕДИКАТОМ stated.statement (прецедент —
    составной вопрос этапа 106: «сказанное определение
    выслушивается целиком»): определение — не вопрос о картинке.
    """
    from . import stated  # лениво: ворота определения (этап 423)

    words = text.normalize(phrase).split()
    name = _referenced(words, state)
    if name is not None and any(roleparse.is_marker(word)
                                 for word in words) \
            and stated.statement(phrase) is None:
        kind = image_class(state, name)
        if kind is not None:
            return _named_reply(name, kind, state)
        return _classify_reply(name, state)
    seen = _seen_question(phrase)
    if seen is not None:
        return _seen_reply(state, seen or None)
    return None
