# -*- coding: utf-8 -*-
"""Тексты ответов ветви зрения (гигиена этапа 218, потолок 500 строк).

Вынесено из visionmind.py по потолку строк методики (503 — лимит 500;
прецедент — opinionhear.py и analogyshow.py тем же этапом, viewstore.py
этапа 113: «файл растёт — делим»). visionmind.py — зрение как знание
(узнавание класса, ближайший вектор, классы, «картинки о слове»),
ЗДЕСЬ живут ТЕКСТЫ ОТВЕТОВ: о названной картинке (named_reply),
классификация (classify_reply), об увиденном (seen_reply — про класс
и всё зрение разом, с видео рядом). Публичные имена прежние: модуль
делегирует, тексты до буквы прежние (проверки этапов 74–90 зовут
visionmind.* и дальше — через переэкспорт).

Кирпичики модуля (по методике: вход, выход, функция):

- named_reply(имя, класс, state) -> (текст, причина, уверенность) —
  ответ о названной картинке (класс с источником; взгляд моста —
  embedvision.watch_image — остаётся у visionmind, здесь текст);
- classify_reply(имя, state) -> (текст, причина, уверенность) —
  ближайший класс с честной силой похожести (этап 77: уверенность
  по близости И по числу примеров класса);
- seen_reply(state, слово | None) -> (текст, причина, уверенность) —
  «что ты видел про кот» / «что ты видел» (этап 89: видео рядом).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import factkind, text, triples
from .passage import plural
from .state import AppState

# Пороги честности классификации (одни на всё зрение — visionmind
# держит свои для узнавания; здесь — для ТЕКСТА уверенности).
STRONG_ALIKE = 0.2
MIN_EXAMPLES = 2


def named_reply(name: str, kind: str, state: AppState) -> Tuple[str, str, str]:
    """Ответ о названной картинке: класс с источником и уверенностью.

    Этап 201 (зрительный мост): вопрос о названной картинке — тоже
    ВЗГЛЯД: признаки картинки из альбома с её классом тихо учат мост
    (embedvision.watch_image) — каждый вопрос повторяет пару
    «признаки -> класс», и повторение накапливает различение вида
    (одного чтения файла мало: гистограмма цвета груба, несколько
    взглядов на тот же класс — честная цена различения; находка живой
    пробы этапа). Мера речи не тронута (тихая учёба), ответ не меняет.
    """
    from . import embedvision, visionmind  # лениво: без цикла импортов

    vector = state.album.features(name)
    if vector is not None:
        embedvision.watch_image(state, name, vector)
    key = visionmind.class_key(state, name)
    memory_kind = state.memory.kind(key) if key is not None else factkind.FACT
    confidence = kind_confidence(memory_kind)
    source = kind_source(memory_kind)
    reply = "На картинке «{}» — «{}» ({}).".format(name, kind, source)
    reason = "класс картинки из памяти: «{}» = «{}»".format(key, kind)
    return reply, reason, confidence


def kind_confidence(kind: str) -> str:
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


def kind_source(kind: str) -> str:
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


def classify_reply(name: str, state: AppState) -> Tuple[str, str, str]:
    """Ответ классификацией: ближайший класс с честной силой похожести.

    Уверенность честна вдвойне (этап 77, ступень R7 — шаг 4): по силе
    похожести (близость ≤ STRONG_ALIKE) И по числу названных примеров
    класса (MIN_EXAMPLES — тот же порог, что MIN_PEERS у аналогии:
    один пример — совпадение, два — закономерность). Одного примера
    мало даже при идеальной близости — в ответе сказано честно, от
    чего зависит уверенность.
    """
    from . import visionmind  # лениво: текст зовёт узнавание

    known = visionmind.classes(state)
    if not known:
        stem = visionmind.spoken_forms(name)[-1] \
            if visionmind.spoken_forms(name) else name
        return ("Картинку «{}» я видел, но классы картинок мне ещё "
                "не назвали — скажите «{} это …», и я начну узнавать "
                "похожие.".format(name, stem),
                "изображение без классов: альбом есть, знаний о нём нет",
                "не уверен")
    found = visionmind.nearest_name(state, name, known)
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


def seen_reply(state: AppState,
               word: Optional[str]) -> Tuple[str, str, str]:
    """Ответ об увиденном: про класс (word) или всё зрение (None).

    Пустое зрение честно пустое: ни одной картинки не видел — так
    и сказано (с приглашением положить в папку опыта). Класса нет —
    честно «не видел», известные классы названы: человек видит, куда
    смотрели глаза.
    """
    from . import visionmind  # лениво: текст зовёт узнавание

    known = visionmind.classes(state)
    total = state.album.count()
    if word is not None:
        found = visionmind.class_word_match(word, known)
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
        # в момент вызова (прецедент: crossmodal сам зовёт visionmind,
        # верхний импорт закольцевал бы ветви).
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
