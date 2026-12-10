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


def _nearest(state: AppState, name: str,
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


def _kind_confidence(kind: str) -> str:
    """Уверенность ответа классом по виду знания (как у фактов).

    Факт команды — «уверен», услышанное/прочитанное — «скорее
    уверен», собственный вывод — «не уверен»: одна лестница
    честности на всё знание.
    """
    if factkind.is_inference(kind):
        return "не уверен"
    if kind == factkind.FACT:
        return "уверен"
    return "скорее уверен"


def _kind_source(kind: str) -> str:
    """Источник класса по виду знания — честное имя источника."""
    if factkind.is_inference(kind):
        return "мой вывод"
    if factkind.is_file(kind):
        return "из файла «{}»".format(factkind.file_name(kind))
    if factkind.is_text(kind):
        return "из вашего текста"
    if factkind.is_talk(kind):
        return "вы сказали в разговоре"
    return "запомнено командой"


def _class_key(state: AppState, name: str) -> Optional[str]:
    """Ключ памяти, хранящий класс картинки (для вида знания) / None."""
    for form in spoken_forms(name):
        for key, _value in state.memory.items():
            if text.normalize(key) == form:
                return key
            sides = triples.parse(key, state.memory.get_fact(key))
            if sides is not None and sides[0] == form:
                return key
    return None


def _named_reply(name: str, kind: str, state: AppState) -> Tuple[str, str, str]:
    """Ответ о названной картинке: класс с источником и уверенностью.

    Этап 201 (зрительный мост): вопрос о названной картинке — тоже
    ВЗГЛЯД: признаки картинки из альбома с её классом тихо учат мост
    (embedvision.watch_image) — каждый вопрос повторяет пару
    «признаки -> класс», и повторение накапливает различение вида
    (одного чтения файла мало: гистограмма цвета груба, несколько
    взглядов на тот же класс — честная цена различения; находка живой
    пробы этапа). Мера речи не тронута (тихая учёба), ответ не меняет.
    """
    vector = state.album.features(name)
    if vector is not None:
        embedvision.watch_image(state, name, vector)
    key = _class_key(state, name)
    memory_kind = state.memory.kind(key) if key is not None else factkind.FACT
    confidence = _kind_confidence(memory_kind)
    source = _kind_source(memory_kind)
    reply = "На картинке «{}» — «{}» ({}).".format(name, kind, source)
    reason = "класс картинки из памяти: «{}» = «{}»".format(key, kind)
    return reply, reason, confidence


def _classify_reply(name: str, state: AppState) -> Tuple[str, str, str]:
    """Ответ классификацией: ближайший класс с честной силой похожести.

    Уверенность честна вдвойне (этап 77, ступень R7 — шаг 4): по силе
    похожести (близость ≤ STRONG_ALIKE) И по числу названных примеров
    класса (MIN_EXAMPLES — тот же порог, что MIN_PEERS у аналогии:
    один пример — совпадение, два — закономерность). Одного примера
    мало даже при идеальной близости — в ответе сказано честно, от
    чего зависит уверенность.
    """
    known = classes(state)
    if not known:
        stem = spoken_forms(name)[-1] if spoken_forms(name) else name
        return ("Картинку «{}» я видел, но классы картинок мне ещё "
                "не назвали — скажите «{} это …», и я начну узнавать "
                "похожие.".format(name, stem),
                "изображение без классов: альбом есть, знаний о нём нет",
                "не уверен")
    found = _nearest(state, name, known)
    if found is None:
        only = list(known)[0]
        return ("«{}» я пока не узнаю: знаю только один класс картинок "
                "— «{}». Назовите хотя бы ещё один, и я начну угадывать "
                "по похожести.".format(name, only),
                "изображение: один класс — сравнивать не с чем",
                "не уверен")
    alike, kind, member = found
    examples = len(known[kind])
    strong = alike <= STRONG_ALIKE and examples >= MIN_EXAMPLES
    confidence = "скорее уверен" if strong else "не уверен"
    close = round((1.0 - alike) * 100)
    tail = ("" if strong else
            " Уверенность зависит от близости и от того, сколько "
            "примеров класса мне назвали: {} {}.".format(
                examples, plural(examples, "пример", "примера",
                                 "примеров")))
    return ("На картинке «{}», скорее всего, «{}»: она похожа "
            "на «{}» (близость {}%). Это вывод по похожести, не факт — "
            "если не так, просто скажите мне верный класс.{}".format(
                name, kind, member, close, tail),
            "вывод по похожести картинок: «{}» ~ «{}» класса «{}»".format(
                name, member, kind),
            confidence)


def _seen_reply(state: AppState, word: Optional[str]) -> Tuple[str, str, str]:
    """Ответ об увиденном: про класс (word) или всё зрение (None).

    Пустое зрение честно пустое: ни одной картинки не видел — так
    и сказано (с приглашением положить в папку опыта). Класса нет —
    честно «не видел», известные классы названы: человек видит, куда
    смотрели глаза.
    """
    known = classes(state)
    total = state.album.count()
    if word is not None:
        found = class_word_match(word, known)
        if found is not None:
            members = known[found]
            names = ", ".join("«{}»".format(one) for one in members)
            return ("Про «{}» я видел {} {} — {} (из изображений).".format(
                        found, len(members),
                        plural(len(members), "картинку", "картинки",
                               "картинок"), names),
                    "из изображений: класс «{}», {} {}".format(
                        found, len(members),
                        plural(len(members), "картинка", "картинки",
                               "картинок")),
                    "скорее уверен")
        if total == 0:
            return ("Картинок я ещё не видел — положите их в папку "
                    "опыта (data/опыт), и я посмотрю.",
                    "из изображений: альбом пуст", "скорее уверен")
        if not known:
            return ("Я видел {} {}, но классы мне ещё не назвали — "
                    "скажите «имя это …».".format(
                        total, plural(total, "картинку", "картинки",
                                      "картинок")),
                    "изображения без классов: альбом есть, знаний нет",
                    "не уверен")
        # Смысл поля, когда точного класса нет (этап 154): «что ты
        # видел про животное» показывает классы-ассоциаты (кот,
        # собака) с честной пометкой «вывод, не факт». Ответ строит
        # crossmodal — модуль смысла над восприятием; импорт
        # в момент вызова (прецедент — cinemind выше: crossmodal сам
        # зовёт visionmind, верхний импорт закольцевал бы ветви).
        from . import crossmodal
        by_meaning = crossmodal.seen_by_meaning(state, word, known)
        if by_meaning is not None:
            return by_meaning
        known_names = ", ".join("«{}»".format(one) for one in known)
        return ("Картинок с классом «{}» я не видел. Знаю классы: "
                "{}.".format(word, known_names),
                "изображения: класс «{}» не назван".format(word),
                "не уверен")
    # Голое «что ты видел»: всё зрение одним списком. Этап 89 (R8 —
    # шаг 5а): видео — тоже увиденное, «что ты видел» называет и его.
    # Кирпичик ветви видео (cinemind.seen_part) зовётся импортом
    # в момент вызова: cinemind сам зовёт visionmind (классы одни
    # на всё зрение), верхний импорт закольцевал бы ветви.
    from . import cinemind
    video = cinemind.seen_part(state)
    if total == 0:
        if video is not None:
            return ("Картинок я ещё не видел, но видел {} (из видео)."
                    .format(video),
                    "из видео: альбом пуст, видеотека есть",
                    "скорее уверен")
        return ("Картинок я ещё не видел — положите их в папку "
                "опыта (data/опыт), и я посмотрю.",
                "изображения: альбом пуст", "скорее уверен")
    tail = ""
    mark = "из изображений"
    if video is not None:
        tail = "; и {}".format(video)
        mark = "из изображений и видео"
    if not known:
        return ("Я видел {} {}, но классы мне ещё не назвали.{}".format(
                    total, plural(total, "картинку", "картинки",
                                  "картинок"), tail),
                "изображения без классов: альбом есть, знаний нет",
                "не уверен")
    parts = ["{} — {}".format(kind, len(members))
             for kind, members in known.items()]
    return ("Я видел {} {}: {}{} ({}).".format(
                total, plural(total, "картинку", "картинки", "картинок"),
                ", ".join(parts), tail, mark),
            "{}: {} {}, {} {}".format(
                mark, len(known),
                plural(len(known), "класс", "класса", "классов"), total,
                plural(total, "картинка", "картинки", "картинок")),
            "скорее уверен")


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
    """
    words = text.normalize(phrase).split()
    name = _referenced(words, state)
    if name is not None and any(roleparse.is_marker(word)
                                 for word in words):
        kind = image_class(state, name)
        if kind is not None:
            return _named_reply(name, kind, state)
        return _classify_reply(name, state)
    seen = _seen_question(phrase)
    if seen is not None:
        return _seen_reply(state, seen or None)
    return None
