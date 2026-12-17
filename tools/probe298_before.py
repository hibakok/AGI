#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО КОДА — этап 298, «СТЫК ПО СМЫСЛУ» (столп «Поглощение
без заминок», уровень 10 планов; движение глубокого разрыва ревизии 85
«Критического разбора», подтверждённого живыми ревизиями 93–95:
порождающее ядро — каскад таблиц ТОЧНЫХ встреч, обобщение субстрата
живёт в догадках (этап 197), но НЕ в главном пути порождения —
проход двойника twinwalk._chain_ranked).

Методика ревизий (раздел 13 METHODOLOGY.md): анализ не доверяет записям
и мерит ФАКТИЧЕСКОЕ поведение живого оборота ДО правок. Никаких правок
кода: только замер. Итог — замороженные числа для выбора механизма
этапа 298.

КОНТЕКСТ (ревизия 96 — та же сессия, ДО этой пробы): плановый кандидат
части 11 «обобщение ВОПРОСНЫХ этажей между предметами по смыслу —
соседи «отв:»-пространства уже измеримы, «отв:мурену» — сосед
«отв:осётра»» ОПРОВЕРГНУТ по коду и живым замером: косинус
«отв:мурена»/«отв:осётра» = -0.891 (ОТРИЦАТЕЛЬНЫЙ — предметы
конкурируют за одни слоты шаблона ответа и отталкиваются: пары
одного окна «отв:всё знаю» ведут в РАЗНЫЕ предметы, так учится
развязка), «отв:мурену» не в словаре вовсе до первой встречи.
Смысловая замена предмета «по соседям» съела бы слова фактов
(граница замера А.7 пробы 297: «отв:рыба» ТОП-1 сосед
«отв:мурены»). Но в ПУБЛИЧНОМ пространстве смысла геометрия жива:
cos(мурена, осётр) = 0.79 (один класс «рыба») против cos(мурена,
тюлень) = 0.50 (чужой класс) — зазор есть, и он в ТОЧНОСТИ
материал требования 5 цели (единое восприятие: смысл одного
предмета проясняет другой).

ВОПРОС ПРОБЫ: можно ли ЧЕСТНО связать сырой предмет с готовым
шаблоном поглощённого брата, не трогая слова фактов. Кандидат
механизма (по замерам ревизии 96): СВЕРКА УЖЕ ПОКОРНЕВАЯ
(twinwalk.rooted: «мурену» и «мурена» — одна корзина «мурен»),
слова сырого предмета живут в «отв:»-пространстве ИЗ УРОКОВ
(«отв:мурена» в словаре с урока «мурена — это рыба»), вопрос
разрешается КОРНЕМ (embedstem.mark_ask: «мурену» -> «отв:мурена»).
Не хватает ОДНОГО: вопросный стык шаблона («конец:сводка ->
всё») у сырого вопроса пуст — семя и вопросные ряды пишутся
только встречами ЭТОГО предмета.

ЗАМЕЧАНИЕ ПО МЕТКЕ (находка замеров этой же пробы, важна для
чтения сцен): признак «поглощение» живёт в ПРИЧИНЕ ответа,
а не в его тексте — поглощённая сводка звучит «всё, знаю
мурену:» со знаками ветви (голос этапа 289), и проступок
«'поглощение' in reply» неверно звал её «ветвью». Сцены ниже
мерят готовность и причину напрямую (absorbtwin.taken).

ЧТО МЕРЯЕМ (шесть сцен):

- СЦЕНА А (порог стыка): косинусы публичного пространства между
  предметами одного класса (мурена/осётр) и чужого (тюлень),
  плюс косинус «отв:»-пары — замороженный ЗАЗОР для порога.
- СЦЕНА Б (чужое эхо сегодня): сырой вопрос на готовом шаблоне —
  сколько чужих слов говорит проход, есть ли своё слово ВООБЩЕ,
  когда поглощение берёт работу (кривая 2–4 встреч; готовность
  и причина меряются напрямую, не по тексту ответа).
- СЦЕНА В (граница наивного стыка): копия вопросных рядов брата
  целиком — наивный перенос НЕ работает: после предметной
  позиции проход умирает на чужих стыках факта (цепи брата
  ждут «отв:осётра» в окне, свои ряды факта мурены пусты).
  Поглощение при этом оживает со ВТОРОЙ встречи (свои цепи
  уже выучены первой встречей) — замер кривой по причине.
- СЦЕНА Г (симуляция механизма-2 — СЕМЯ БРАТА): стык первого шага
  живёт в СЕМЕНИ embedfirst (замер разбора: вопросные ряды покрывают
  пары ВНУТРИ ответа), у сырого вопроса семя пусто. Ярус мог бы
  читать СЕМЯ вопрос-брата (публичный смысл >= 0.75) — структурное
  слово шаблона («всё») не несёт предмета, подмены предмета НЕТ
  вовсе; предметная позиция («всё знаю -> ЧТО») остаётся СВОИМ
  этажам. Замер: проход на ПЕРВОЙ встрече — свой предмет, сверка
  с ответом ветви, длина прохода (дотянули ли свои цепи уроков).
- СЦЕНА Д (границы стыка-2): (1) чужой класс — перенос НЕ должен
  звучать чужим предметом: зазор публичного смысла отдаёт
  ближайшего брата (0.79 против 0.50), у чужого класса свой
  предмет; (2) чужой ФАКТ — слова факта приходят из своих
  цепей, перенос шаблона не подставляет чужой факт (уроки
  одинаковые — контроль фактов одинаковых, отличные — замер
  слов океана); (3) девственный предмет — стык молчит.
- СЦЕНА Е (стабильность): контрольный поглощённый предмет
  (девятая встреча осётра) — стык ничего не ломает в готовом
  виде.

Запуск: python tools/probe298_before.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_turn  # noqa: E402

MEETS = 8


def _fresh():
    from agi.core.state import AppState
    return AppState(ram=True)


def _teach_sturgeon(state):
    """Готовый вид: осётр выучен и поглощён (8 встреч сводки)."""
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)


def _teach_murena(state):
    """Сырой предмет: уроки без единой встречи сводки."""
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)


def _public_cos(model, one: str, other: str):
    """Косинус публичных векторов двух слов / None (model — Embed)."""
    i1, i2 = model._vocab.get(one), model._vocab.get(other)
    if i1 is None or i2 is None:
        return None
    v1, v2 = model._vec_in[i1], model._vec_in[i2]
    n1 = math.sqrt(sum(x * x for x in v1))
    n2 = math.sqrt(sum(x * x for x in v2))
    if n1 < 1e-9 or n2 < 1e-9:
        return None
    return sum(a * b for a, b in zip(v1, v2)) / (n1 * n2)


def scene_a() -> None:
    """СЦЕНА А: порог стыка — замороженные косинусы пар."""
    print("=== СЦЕНА А: зазор публичного смысла (порог стыка) ===")
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    pairs = [
        ("мурена", "осётр", "один класс"),
        ("мурена", "тюлень", "чужой класс (урок тюленя нет — контроль None)"),
    ]
    # тюлень без урока не живёт — добавим урок для честного замера
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень живёт в океане", state)
    pairs = [
        ("мурена", "осётр", "один класс «рыба»"),
        ("мурена", "тюлень", "чужой класс «зверь»"),
        ("осётр", "тюлень", "чужой класс «зверь»"),
        ("мурена", "мурену", "своя форма (проверка корзины)"),
    ]
    for one, other, kind in pairs:
        value = _public_cos(state.embed, one, other)
        print("А.1 cos({}, {}) = {} — {}".format(
            one, other,
            "None (нет в словаре)" if value is None else round(value, 3),
            kind))
    # «отв:»-пара для контраста (ожидание: отрицательный)
    value = _public_cos(state.embed, "отв:мурена", "отв:осётра")
    print("А.2 cos(отв:мурена, отв:осётра) = {} — «отв:»-пара"
          "".format("None" if value is None else round(value, 3)))
    # косинус до ПЕРВОЙ встречи мурены — материал стыка ДО опыта встреч
    print("А.3 пороги публичных соседей: meaning_meet={}, min_norm={}"
          "".format(state.embed.meaning_meet, state.embed.min_norm))


def _turn_probe(state, phrase):
    """Оборот как в repl.turn, возвращающий (ответ, причина, kind).

    Мера поглощения читается по ПРИЧИНЕ (не по тексту): поглощённая
    сводка звучит словами ветви со знаками — проступок по тексту
    неверно звал поглощение «ветвью» (находка этой пробы).
    """
    from agi.core import absorbtwin, answerkind, mind

    state.embed.hear(phrase)
    state.embed.own.asked(phrase)
    reply, reason, _conf = mind.think_with_source(phrase, state)
    kind = answerkind.kind(reason)
    taken = absorbtwin.taken(state, kind, reply)
    if taken is not None:
        reply, reason = taken[0], taken[1]
    state.embed.own.done(reply, kind=kind)
    return reply, reason, kind


def scene_b() -> None:
    """СЦЕНА Б: чужое эхо сегодня — цена сырого вопроса."""
    print("=== СЦЕНА Б: чужое эхо (проход сырого вопроса) ===")
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    from agi.core import twinwalk
    reply, reason, _kind = _turn_probe(state, "что ты знаешь про мурену")
    print("Б.1 ответ ветви: {!r}".format(reply[:80]))
    walked = twinwalk.walk(state.embed, state.twin.tail("сводка"),
                           state.embed.own.ask_words())
    clean = [twinwalk._clean(word) for word in walked]
    own_words = [w for w in clean if "мурен" in w]
    foreign = [w for w in clean if "осётр" in w]
    print("Б.2 проход: {!r}".format(clean))
    print("Б.3 своих слов {} чужих {}".format(len(own_words),
                                              len(foreign)))
    # Кривая готовности по встречам 2–4 (причина — по taken).
    for meeting in range(2, 5):
        _reply, reason, _k = _turn_probe(state, "что ты знаешь про мурену")
        seqs = state.twin.seqs("сводка")
        totals = state.twin.totals("сводка")
        who = "поглощение" if reason.startswith("поглощение") else "ветвь"
        print("Б.4.{} встреча {}: склад={}/{} причина={!r}".format(
            meeting, who, seqs, totals, reason[:50]))


def scene_c() -> None:
    """СЦЕНА В: граница наивного стыка — копия рядов брата."""
    print("=== СЦЕНА В: наивная копия рядов (граница механизма) ===")
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    model = state.embed
    from agi.core import twinwalk
    import copy
    bucket_sturgeon = model._tnexts.get("отв:осётра", {})
    model._tnexts["отв:мурена"] = copy.deepcopy(bucket_sturgeon)
    # Первый оборот: сработает ли копия (проход ДО учёбы ответа).
    reply, reason, _kind = _turn_probe(state, "что ты знаешь про мурену")
    walked = twinwalk.walk(model, state.twin.tail("сводка"),
                           model.own.ask_words())
    clean = [twinwalk._clean(word) for word in walked]
    print("В.1 проход с копией рядов (1-я встреча): {!r}".format(clean))
    print("    своих {} чужих {}; причина={!r}".format(
        sum(1 for w in clean if "мурен" in w),
        sum(1 for w in clean if "осётр" in w), reason[:40]))
    # Кривая после копии: поглощение со 2-й встречи (свои цепи живы).
    for meeting in range(2, 4):
        _reply, reason, _k = _turn_probe(
            state, "что ты знаешь про мурену")
        print("В.2.{} причина={!r} склад={}/{}".format(
            meeting, reason[:50], state.twin.seqs("сводка"),
            state.twin.totals("сводка")))


def _seam_row(model, ask, window):
    """Симуляция яруса СТЫКА-2: перевод СЕМЕНИ вопросу брата.

    Двусторонний перевод (кандидат механизма по замерам ревизии 96
    и разбору индексов живой пробы): стык ПЕРВОГО шага у готового
    вопроса живёт НЕ в embedq (вопросные ряды покрывают пары ВНУТРИ
    ответа: prev/last — слова самого ответа), а в СЕМЕНИ embedfirst
    («вопрос -> первое слово ответа») и ПАРНОМ индексе («конец
    прошлого ответа -> первое слово нового»). У сырого вопроса
    пусты ОБА — потому первый шаг и умирает.

    Механизм-2 меряет честную половину: СЕМЯ БРАТА. Что делаем
    (симуляция БЕЗ правки кода):

    (1) брат — «отв:»-слово с ЖИВЫМ семенем (qfirsts) и вопросными
        рядами, чей публичный корень близок корню сырого вопроса
        (косинус >= SEAM_MIN, сцена А: зазор 0.79/0.50);
    (2) читается СЕМЯ брата (первое слово ответа — «отв:всё»):
        структурные слова шаблона НЕ несут предмета, подмены
        предмета нет вовсе — семя честно сажает ШАБЛОН;
    (3) ДАЛЬШЕ проход ведут СВОИ этажи: после первого слова окно
        несёт слова ответа; предметная позиция («всё знаю ->
        ЧТО») решается вопросным рядом СВОЕГО вопроса (он пишется
        первой же встречей) либо падает к парному — замер сцены Г
        и проверяет, дотянут ли СВОИ цепи уроков предметную позицию.
    Возврат — список кандидатов семени (пустой: брата нет).
    """
    if not ask:
        return []
    brother = _meaning_brother(model, ask[-1])
    if brother is None:
        return []
    from agi.core import embedfirst

    return embedfirst.row_first(model, [brother])


def _meaning_brother(model, marked):
    """Ближайший вопрос-брат по публичному смыслу (косинус >= порога).

    marked — слово «отв:»-пространства сырого вопроса («отв:мурена»).
    Брат — «отв:»-слово с ЖИВЫМИ вопросными рядами (tnexts), чей
    ПУБЛИЧНЫЙ корень близок публичному корню вопроса (косинус).
    Порог SEAM_MIN — заморожен сценой А (0.75: зазор 0.79/0.50).
    None — брата нет (девственный предмет или чужие классы).
    """
    from agi.core import morph, ownmodel

    mark = ownmodel.OwnModel.MARK
    bare = marked[len(mark):] if marked.startswith(mark) else marked
    stem = morph.stem(bare)
    pub = _public_brother(model, stem)
    if pub is None:
        return None
    best = None
    best_cos = SEAM_MIN
    for word in model._vocab:
        if not word.startswith(mark) or word == marked:
            continue
        if ownmodel.OwnModel.is_end(word):
            continue
        inner = model._tnexts.get(word)
        if not inner:
            continue  # брат обязан иметь вопросные ряды
        from agi.core import embedfirst
        if not embedfirst.row_first(model, [word]):
            continue  # брат обязан иметь ЖИВОЕ семя первого шага
        other_cos = _public_cos(model, pub,
                                 morph.stem(word[len(mark):]))
        if other_cos is not None and other_cos > best_cos:
            best, best_cos = word, other_cos
    return best


SEAM_MIN = 0.75


def _public_brother(model, stem):
    """Публичное слово корзины stem (первое в словаре) / None."""
    for word in model._vocab:
        if not word.startswith("отв:") and morph_stem(word) == stem:
            return word
    return None


def morph_stem(word):
    """Корень слова (ленивый import морфологии)."""
    from agi.core import morph
    return morph.stem(word)


def scene_d() -> None:
    """СЦЕНА Г: симуляция ДВУСТОРОННЕГО ПЕРЕВОДА (механизм-2)."""
    print("=== СЦЕНА Г: двусторонний перевод (механизм-2) ===")
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    model = state.embed
    from agi.core import twinwalk
    # ручной проход с ярусом стыка на каждом шаге
    tail = state.twin.tail("сводка")
    ask = ["отв:мурена"]
    walked = []
    marked_chain = []
    complete = False
    for _ in range(60):
        window = (tail + marked_chain)[-model.context:]
        if ask:
            window = ask + window[1:]
        ranked = twinwalk._chain_ranked(model, window, ask,
                                         tail + marked_chain)
        fresh = [w for w in ranked
                 if w != window[-1]
                 or twinwalk._pair_knows(model, window, w)]
        if not fresh and ask and not marked_chain:
            fresh = [w for w in _seam_row(model, ask, window)
                     if w != window[-1]]
        if not fresh:
            break
        if ownmodel_is_end(fresh[0]):
            complete = True
            break
        marked_chain.append(fresh[0])
        walked.append(twinwalk._clean(fresh[0]))
    print("Г.1 проход с ярусом стыка: {!r}".format(walked))
    print("    своих {} чужих {} полный={}".format(
        sum(1 for w in walked if "мурен" in w),
        sum(1 for w in walked if "осётр" in w), complete))
    # сверка с настоящим ответом ветви
    reply, _reason, _k = _turn_probe(state, "что ты знаешь про мурену")
    reply_words = twinwalk.reply_words(model, reply)
    print("Г.2 сверка с ответом ветви: {}".format(
        twinwalk.rooted(walked, reply_words)))
    print("    ответ ветви: {!r}".format(reply_words))


def ownmodel_is_end(word):
    """Знак ли конца (заглушка для читаемости симуляции)."""
    from agi.core import ownmodel
    return ownmodel.OwnModel.is_end(word)


def scene_e() -> None:
    """СЦЕНА Д: границы стыка-2 — чужой класс, девственный предмет."""
    print("=== СЦЕНА Д: границы стыка-2 ===")
    # Д.1: чужой класс — у мурены братом должен стать осётр (0.79),
    # НЕ тюлень (0.50): тюлень поглощён, осётра нет.
    state = _fresh()
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень живёт в океане", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про тюленя", state)
    _teach_murena(state)
    model = state.embed
    brother = _meaning_brother(model, "отв:мурена")
    print("Д.1 брат мурены при поглощённом тюлене: {!r}".format(brother))
    # Д.2: девственный предмет — брата нет.
    state2 = _fresh()
    _teach_sturgeon(state2)
    virgin = _meaning_brother(state2.embed, "отв:краб")
    print("Д.2 девственный предмет: брат={!r} (стык молчит)".format(virgin))
    # Д.3: свой предмет — братом становится другой предмет класса.
    state3 = _fresh()
    _teach_sturgeon(state3)
    _teach_murena(state3)
    brother3 = _meaning_brother(state3.embed, "отв:мурена")
    print("Д.3 брат мурены при живом осётре: {!r}".format(brother3))
    # Д.4: контроль готового вида не тронут.
    reply, reason, _k = _turn_probe(state3, "что ты знаешь про осётра")
    print("Д.4 контроль осётра (9-я встреча): причина={!r}".format(
        reason[:60]))


def scene_f() -> None:
    """СЦЕНА Е: контроль — готовый вид не тронут (девятая встреча)."""
    print("=== СЦЕНА Е: контроль готового вида ===")
    state = _fresh()
    _teach_sturgeon(state)
    reply, reason, _kind = _turn_probe(state, "что ты знаешь про осётра")
    print("Е.1 девятая встреча осётра: причина={!r}".format(reason[:60]))
    print("Е.2 готовность вида: {}".format(state.twin.ready("сводка")))


def main() -> int:
    print("ПРОБА 298 ДО КОДА — стык по смыслу в каскаде двойника\n")
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    print()
    scene_e()
    print()
    scene_f()
    print("\nИТОГ: числа заморожены — выбор механизма этапа 298"
          " по этим замерам.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
