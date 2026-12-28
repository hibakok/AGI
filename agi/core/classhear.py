# -*- coding: utf-8 -*-
"""Слух пачки класса: «зола, крап и бусина — пёстры» — тройка на
члена (этап 473).

КОРЕННАЯ РАНА (фронт «единая петля роста», шаг 5 части 15 —
«программы, пишущие знание»; замер ДО кода — tools/
probe473_before.py, сцены А–В КРАСНЫЕ): знание росло только
одиночными декларациями «X это Y». Человек учит классы ПАЧКОЙ —
«зола, крап и бусина — пёстры», «зола и крап это пёстры» —
а форма погибала: выслушивание писало ОДНУ мусорную многословную
тройку «зола крап и бусина = пёстры», которую живая таблица знания
(однословные стороны) не видит ВООБЩЕ. Выученного класса нет,
выбор по классу невозможен, самоучитель молчит — вход знания был
заперт для естественной речи пачкой.

ПОЧЕМУ НЕ КУЗНИЦА (правило фронта, с этапа 462): кузница пишет
программы из ПАР материала — у неё нет слуха живой речи. Слух —
врождённая функция организма (stated и его семья); замер раны
показывает форму, которую кузница выучить не может — рукописная
ветвь оправдана измерением.

ЛЕЧЕНИЕ — дорога ПАЧКИ в семье выслушивания тройки (stated.reply,
ДО одиночной дороги): субъект-пачка (члены через запятые и союз
«и») + значение-ОДНО-СЛОВО -> тройка НА ЧЛЕНА, класс приведён
к единственному числу ОДНИМ источником с гипотезой кузницы
(classword.reduce_class — таблица главнее морфологии).
Члены собираются ИЗ СЫРОЙ фразы: нормализация запятые убирает,
а запятая — граница члена («зола, крап и бусина» нормализацией
стала бы «зола крап и бусина» — союз разрезал бы члена надвое).

Границы честности:

- СВЯЗЬ ОБЯЗАТЕЛЬНА («это»/«—»): пачка без связи («зола и крап
  пёстры») — не определение, а догадка смысла (meaninglisten —
  роль по опыту); мусорная тройка не пишется;
- значение МНОГОСЛОВНО — прежняя одиночная дорога (одна тройка,
  как сегодня: «столицы это крупные города» — не пачка класса);
- ворота определения — САМИ stated.statement (роль, отрицание,
  вопрос, причина): пачка живёт ВНУТРИ прошедших ворот;
- член с ЖИВЫМ другим классом — спор назван сразу (dispute_note,
  та же валюта, что у одиночной тройки); факт не перезаписывается,
  вывод подтверждается фактом (правила stated побитово).

Кирпичики модуля (по методике: вход, выход, функция):

- pack_members(phrase, y) -> (члены, класс) / None — сырой разбор
  пачки: члены по запятым и «и», значение — одно слово;
- heard(phrase, x, y, state) -> (текст, причина, уверенность) /
  None — дорога пачки: тройка на члена (валюта stated).

Модуль — слух ветви выслушивания: знает stated (тексты и словарь
существительных), triples, factkind, bio и AppState; ни про
консоль, ни про кузницу, ни про хранение он не знает.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional, Tuple

from . import bio, text, triples

if TYPE_CHECKING:  # только для аннотаций (цикл импортов с state)
    from .state import AppState

# Союз перечисления — граница членов (живая речь: «зола и крап»).
AND_WORD = "и"


def _raw_left(phrase: str) -> Optional[List[str]]:
    """Сырые слова стороны субъекта по связи / None.

    Связь ищется в СЫРЫХ словах («это» или отдельно стоящее «—» —
    та же пара связей, что у stated.statement/_dash_to_link):
    левая сторона — слова до первой связи. None — связи нет.
    """
    words = (phrase or "").split()
    for index in range(1, len(words) - 1):
        if words[index] == triples.LINK or words[index] == "—":
            return words[:index]
    return None


def pack_members(phrase: str, y: str
                 ) -> Optional[Tuple[List[str], str]]:
    """Сырой разбор пачки: (члены, класс) / None.

    Значение y (нормализованное выслушиванием) обязано быть ОДНИМ
    словом — класс пачки. Члены собираются из СЫРОЙ левой стороны:
    запятая — граница члена, слово «и» — союз перечисления внутри
    куска; каждый кусок нормализуется сам (многословный кусок без
    союза — один член: «красный кот и пёс» -> члены «красный кот»,
    «пёс»). Членов меньше двух — не пачка (одиночная дорога stated
    побитово прежняя).
    """
    if " " in (y or "").strip():
        return None  # значение многословно — не класс пачки
    left = _raw_left(phrase)
    if not left:
        return None
    chunks: List[str] = []
    current: List[str] = []
    for word in left:
        stripped = word.rstrip(",")
        tail_comma = word.endswith(",")
        if stripped:
            current.append(stripped)
        if tail_comma:
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    if not chunks:
        return None
    members: List[str] = []
    for chunk in chunks:
        # союз «и» внутри куска — граница члена («крап и бусина» ->
        # члены «крап», «бусина»); «и» в начале/конце куска — мусор
        # речи, честно снимается
        pieces = []
        piece: List[str] = []
        for word in chunk.split():
            if word == AND_WORD:
                if piece:
                    pieces.append(" ".join(piece))
                    piece = []
                continue
            piece.append(word)
        if piece:
            pieces.append(" ".join(piece))
        for piece_text in pieces:
            member = text.normalize(piece_text)
            if member:
                members.append(member)
    if len(members) < 2:
        return None  # не пачка — одиночная дорога выслушивания
    return members, text.normalize(y)


def heard(phrase: str, x: str, y: str, state: "AppState"
          ) -> Optional[Tuple[str, str, str]]:
    """Дорога пачки класса: (текст, причина, уверенность) / None.

    Зовётся stated.reply СРАЗУ после ворот statement (роль, вопрос,
    отрицание уже прошли) и ДО одиночной дороги тройки: субъект —
    пачка (pack_members нашёл двух и более членов) -> каждый член
    пишется тройкой с ПРИВЕДЁННЫМ классом. Валюта одиночной дороги
    побитово: вид «из разговора», уверенность «скорее уверен»,
    спор с чужими значениями называется сразу (dispute_note),
    факт не перезаписывается, вывод подтверждается фактом (стал
    фактом от ваших слов), корень подлежащего выучивается
    существительным (state.nounwords), летопись роста — событием
    «из разговора» на члена. None — не пачка: одиночная дорога
    stated работает как была.
    """
    from . import factkind, forge_knowledge  # лениво: без циклов
    from . import classword  # один источник приведения класса
    from .stated import _learn_subject_noun

    pack = pack_members(phrase, y)
    if pack is None:
        return None
    members, klass = pack
    klass = classword.reduce_class(klass, forge_knowledge.table(state))
    written: List[str] = []
    confirmed: List[str] = []
    kept: List[str] = []
    for member in members:
        key = triples.triple_key(member, klass)
        kind = state.memory.kind(key)
        if kind == factkind.FACT:
            kept.append(member)  # факт главнее услышанного — молчим
            continue
        if kind == factkind.INFERENCE:
            # услышанное подтверждает вывод — стал фактом (правило
            # одиночной дороги stated побитово)
            state.memory.set_fact(key, klass, factkind.FACT)
            confirmed.append(member)
            continue
        triples.set_triple(state.memory, member, klass, factkind.TALK)
        written.append(member)
        _learn_subject_noun(member, state)
        state.bio.note("из разговора", bio.triple_subject(member, klass))
    if not written and not confirmed:
        return None  # вся пачка уже известна фактом — повтор
        # отвечает факт (одиночная дорога ниже не тронется: ключ
        # пачки многословен, но ни одной новой записи — честно None,
        # прежний путь ответит знанием)
    shown = [member for member in members if member in written]
    reply = ("Услышал и запомнил: {} — {} — «{}» (запомнил каждого "
             "члена пачки: {}).".format(
                 ", ".join("«{}»".format(m) for m in shown or members),
                 triples.LINK, klass,
                 " ".join(sorted(set(written) | set(confirmed)))))
    reason = ("из разговора: пачка класса «{}» — {} членов".format(
        klass, len(members)))
    note = triples.dispute_note(state.memory, members[0])
    for member in members[1:]:
        one = triples.dispute_note(state.memory, member)
        if one and one != note:
            note = (note + " " + one) if note else one
    if note:
        reply += " " + note
    if confirmed:
        reply += (" Мой вывод о {} стал фактом от ваших "
                  "слов.".format(", ".join(
                      "«{}»".format(m) for m in confirmed)))
    if kept:
        reply += (" {} я уже знаю фактом — не "
                  "перезаписываю.".format(", ".join(
                      "«{}»".format(m) for m in kept)))
    return reply, reason, "скорее уверен"
