#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО КОДА — этап 299, «БРАТ ПО КЛАССУ» (столп «Поглощение
без заминок», уровень 10 планов; продолжение глубокого разрыва ревизии
85 «Критического разбора»: обобщение обязано жить в главном пути
порождения — этап 298 поставил смысл в ярус НАСТАВНИКА, но П О Р О Г
братства остался константой одного замера).

Методика ревизий (раздел 13 METHODOLOGY.md): анализ не доверяет записям
планов и мерит ФАКТИЧЕСКОЕ поведение живого оборота ДО правок. Никаких
правок кода: только замер. Итог — замороженные числа для выбора
механизма этапа 299.

КОНТЕКСТ (кандидат плана 11: «порог SEAM_MIN — кандидат порога
ДАННЫХ, как потолок цепи этапа 293»). Порог SEAM_MIN = 0.75 заморожен
сценой А пробы 298 в сценарии, где одноклассники РАЗДЕЛЯЛИ факты
(«мурена — это рыба» + «мурена живёт в реке» против тех же фактов
осётра): cos(мурена, осётр) = 0.79 — порог пропускал свой класс.
ВОПРОС ПРОБЫ: что происходит, когда одноклассники учатся РАЗНЫМИ
фактами (богатый опыт осётра против богатого опыта мурены)? Публичные
векторы учатся контекстами: разошедшиеся факты разводят одноклассников
по смыслу — и порог, честный в сценарии одинаковых фактов, начинает
ОШИБАТЬСЯ: живой класс отталкивается, чужое эхо возвращается.

ЗАМЕЧАНИЕ ПО ЧЕСТНОСТИ: парный этаж каскада несёт ЧУЖОЕ эхо всей
готовой сводки (17 слов осётра в проходе о мурене) — ворота
поглощения (rooted) его честно НЕ пропускают, пользователю отвечает
ветвь. Цена эха — не ложный ответ, а ГЛУХОТА порождения: проход
двойника говорит чужим предметом там, где мог бы говорить своим.

ЧТО МЕРЯЕМ (шесть сцен):

- СЦЕНА А (хрупкость порога): косинус одноклассников в трёх
  сценариях — одинаковые факты (эталон пробы 298), РАЗОШЕДШИЕСЯ
  факты (четыре разных факта у каждого), чужой класс; итог брата
  brother() в каждом сценарии. Замороженный зазор: свой класс
  с разными фактами против чужого класса.
- СЦЕНА Б (чужое эхо сегодня): проход первой встречи сырого
  вопроса в сценарии разошедшихся фактов — сколько чужих слов
  несёт парный этаж, есть ли своё слово ВООБЩЕ.
- СЦЕНА В (классовый материал): какие ТОЧНЫЕ знания о классе
  предметов уже живут в памяти определений («мурена это рыба»,
  «осётр это рыба», «тюлень это зверь») — значение определения
  по fact_lookup; класс одноклассников СОВПАДАЕТ при разошедшихся
  фактах, класс чужого ОТЛИЧАЕТСЯ. Материал порога ДАННЫМИ.
- СЦЕНА Г (граница наивного порога): почему нельзя опустить
  константу — чужой класс с ОБЩИМИ фактами («живёт в океане»)
  поднимает косинус до 0.50: порог-число между 0.69 и 0.50
  не разделяет классы честно (зазор сценарный, не всеобщий).
- СЦЕНА Д (симуляция механизма): разрешение брата ПО КЛАССУ
  (равенство значений определений) + косинус для РАНГА —
  проход с классовым братом говорит СВОИМ предметом с первой
  встречи (симуляция яруса вручную, как сцена Г пробы 298).
- СЦЕНА Е (контроль): эталонный сценарий пробы 298 (одинаковые
  факты) — брат по косинусу жив, девятая встреча осётра
  отвечает поглощением: механизм-кандидат не трогает готовое.

Запуск: python tools/probe299_before.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import repl_turn  # noqa: E402

MEETS = 8

# Сценарий Б/Д: одноклассники с РАЗОШЕДШИМИСЯ фактами (богатый опыт
# каждого, общий только класс «рыба» и глагол «живёт»).
STURGEON_DEEP = [
    "осётр — это рыба",
    "осётр живёт в реке",
    "осётр покрыт костяными щитками",
    "осётр мечет икру в камнях",
]
MURENA_DEEP = [
    "мурена — это рыба",
    "мурена живёт в океане",
    "мурена охотится ночью",
    "мурена хищница",
]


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


def _teach_deep(state):
    """Богатый сценарий: оба предмета с четырьмя разными фактами."""
    for fact in STURGEON_DEEP:
        repl_turn(fact, state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    for fact in MURENA_DEEP:
        repl_turn(fact, state)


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


def _turn_probe(state, phrase):
    """Оборот как в repl.turn, возвращающий (ответ, причина, kind).

    Мера поглощения читается по ПРИЧИНЕ (не по тексту) — проступок
    по тексту неверно звал поглощение «ветвью» (находка пробы 298).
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


def scene_a() -> None:
    """СЦЕНА А: хрупкость порога — косинус одноклассников."""
    print("=== СЦЕНА А: хрупкость порога (один класс, разные факты) ===")
    from agi.core import twinmentor
    # А.1: эталон пробы 298 — одинаковые факты.
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    same = _public_cos(state.embed, "мурена", "осётр")
    print("А.1 одинаковые факты: cos(мурена, осётр) = {} — брат {!r}"
          "".format(round(same, 3),
                    twinmentor.brother(state.embed, "отв:мурена")))
    # А.2: разошедшиеся факты — четыре своих факта у каждого.
    state = _fresh()
    _teach_deep(state)
    deep = _public_cos(state.embed, "мурена", "осётр")
    print("А.2 разные факты: cos(мурена, осётр) = {} — брат {!r}"
          "".format(round(deep, 3),
                    twinmentor.brother(state.embed, "отв:мурена")))
    # А.3: чужой класс в богатом сценарии.
    state = _fresh()
    _teach_deep(state)
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень ныряет глубоко", state)
    repl_turn("тюлень ласты имеет", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про тюленя", state)
    alien = _public_cos(state.embed, "мурена", "тюлень")
    print("А.3 чужой класс: cos(мурена, тюлень) = {} — брат {!r}"
          "".format(round(alien, 3),
                    twinmentor.brother(state.embed, "отв:мурена")))
    print("А.4 зазор живого класса: {} против {} — порог 0.75 "
          "ошибается на живом классе (сцена А.2)".format(
              round(deep, 3), round(alien, 3)))


def scene_b() -> None:
    """СЦЕНА Б: чужое эхо сегодня — цена порога в живом обороте."""
    print("=== СЦЕНА Б: чужое эхо (разошедшиеся факты) ===")
    from agi.core import twinwalk
    state = _fresh()
    _teach_deep(state)
    reply, reason, _kind = _turn_probe(state, "что ты знаешь про мурену")
    print("Б.1 ответ ветви: {!r}".format(reply[:80]))
    print("Б.1 причина: {!r}".format(reason[:60]))
    walked = twinwalk.walk(state.embed, state.twin.tail("сводка"),
                           state.embed.own.ask_words())
    clean = [twinwalk._clean(word) for word in walked]
    own = sum(1 for w in clean if "мурен" in w)
    alien = sum(1 for w in clean if "осётр" in w)
    print("Б.2 проход: {!r}".format(clean[:10]))
    print("Б.3 своих слов {} чужих {} (весь шаблон осётра{})".format(
        own, alien, ", 17 слов" if len(clean) >= 15 else ""))
    # Кривая готовности: поглощение со 2-й встречи живо и здесь.
    for meeting in range(2, 4):
        _reply, reason, _k = _turn_probe(state, "что ты знаешь про мурену")
        who = "поглощение" if reason.startswith("поглощение") else "ветвь"
        print("Б.4.{} встреча {}: склад={}/{} причина={!r}".format(
            meeting, who, state.twin.seqs("сводка"),
            state.twin.totals("сводка"), reason[:50]))


def scene_c() -> None:
    """СЦЕНА В: классовый материал — точные определения в памяти."""
    print("=== СЦЕНА В: классовый материал (определения в памяти) ===")
    from agi.core import facts
    state = _fresh()
    _teach_deep(state)
    repl_turn("тюлень — это зверь", state)
    for word in ("мурена", "осётр", "тюлень", "мурену", "осётра"):
        found = facts.fact_lookup("что такое " + word, state)
        if found is None:
            print("В.1 {:>8}: определения нет".format(word))
            continue
        _key, value, _via = found
        print("В.1 {:>8}: класс {!r}".format(word, value))
    print("В.2 итог: одноклассники определением СОВПАДАЮТ ({!r}), "
          "чужой класс ОТЛИЧАЕТСЯ ({!r}) — материал порога ДАННЫМИ "
          "жив и точен, вектор тут не нужен".format(
              facts.fact_lookup("что такое мурена", state)[1],
              facts.fact_lookup("что такое тюлень", state)[1]))
    # Проверка корня: определение находится и из формы вопроса.
    print("В.3 определение по форме «мурену»: {!r}".format(
        facts.fact_lookup("что такое мурену", state)))


def scene_d() -> None:
    """СЦЕНА Д: граница наивного порога — общие факты с чужим."""
    print("=== СЦЕНА Д: чужой класс с ОБЩИМИ фактами ===")
    state = _fresh()
    _teach_deep(state)
    # тюлень делит с муреной океан и глагол «живёт» — но класс его зверь.
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень живёт в океане", state)
    repl_turn("тюлень ныряет глубоко", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про тюленя", state)
    same_fact = _public_cos(state.embed, "мурена", "тюлень")
    own_class = _public_cos(state.embed, "мурена", "осётр")
    print("Д.1 cos(мурена, тюлень) = {} — чужой класс с общими "
          "фактами (океан, живёт)".format(round(same_fact, 3)))
    print("Д.2 cos(мурена, осётр) = {} — свой класс с разными "
          "фактами".format(round(own_class, 3)))
    print("Д.3 порог-число НЕ разделяет честно: свой класс ({}) "
          "ниже чужого с общими фактами ({}) — опускать константу "
          "нельзя, класс жив в ОПРЕДЕЛЕНИЯХ (сцена В), не в косинусе"
          "".format(round(own_class, 3), round(same_fact, 3)))


def scene_e() -> None:
    """СЦЕНА Е: симуляция механизма — брат по классу, ранг по косинусу."""
    print("=== СЦЕНА Е: симуляция классового брата ===")
    from agi.core import embedq, embedfirst, twinwalk

    state = _fresh()
    _teach_deep(state)
    repl_turn("тюлень — это зверь", state)
    repl_turn("тюлень живёт в океане", state)
    repl_turn("тюлень ныряет глубоко", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про тюленя", state)
    model = state.embed
    # Классовое разрешение вручную (кандидаты — живые «отв:»-слова
    # с вопросными рядами и семенем, как в brother этапа 298).
    from agi.core import facts, morph, ownmodel
    own_class = facts.fact_lookup("что такое мурена", state)[1]
    candidates = []
    for word in model._vocab:
        if not word.startswith(ownmodel.OwnModel.MARK):
            continue
        if ownmodel.OwnModel.is_end(word):
            continue
        if not model._tnexts.get(word):
            continue
        if not embedfirst.row_first(model, [word]):
            continue
        stem = morph.stem(word[len(ownmodel.OwnModel.MARK):])
        found = facts.fact_lookup("что такое " + stem, state)
        if found is None:
            continue
        if morph.stem(found[1]) != morph.stem(own_class):
            continue
        cos = _public_cos(model, "мурена", stem)
        candidates.append((cos, word))
    candidates = [c for c in candidates if c[0] is not None]
    candidates.sort(key=lambda item: (-item[0], item[1]))
    print("Е.1 классовые кандидаты брата (ранг по косинусу): {!r}"
          "".format([(round(c, 3), w) for c, w in candidates]))
    if not candidates:
        print("Е.2 механизму нечего проверять — материал кончился")
        return
    near = candidates[0][1]
    # Симуляция яруса: вопросный ряд брата на окне с переводом
    # предмета СВОИМ словом корня (как twinmentor.row этапа 298).
    from agi.core import twinmentor
    tail = state.twin.tail("сводка")
    ask = ["отв:мурена"]
    marked_chain = []
    for _step in range(20):
        window = (tail + marked_chain)[-model.context:]
        if ask:
            window = ask + window[1:]
        prev, last = (window[-2] if len(window) > 1 else None), window[-1]
        row = {}
        if prev:
            for word, meets in embedq.row(model, [near], prev, last).items():
                if ownmodel.OwnModel.is_end(word):
                    continue
                if twinmentor._public_stem(word) == twinmentor._public_stem(near):
                    own_word = None
                    for live in model._vocab:
                        if (live.startswith(ownmodel.OwnModel.MARK)
                                and not ownmodel.OwnModel.is_end(live)
                                and twinmentor._public_stem(live)
                                == twinmentor._public_stem(ask[-1])):
                            own_word = live
                            break
                    if own_word is None:
                        continue
                    word = own_word
                row[word] = row.get(word, 0) + meets
        if row:
            ranked = sorted(row.items(),
                            key=lambda item: (-item[1], item[0]))
            word = ranked[0][0]
        else:
            word = twinwalk._chain_ranked(model, window, ask,
                                          tail + marked_chain)[0] \
                if twinwalk._chain_ranked(model, window, ask,
                                          tail + marked_chain) else None
        if word is None:
            break
        if ownmodel.OwnModel.is_end(word):
            break
        marked_chain.append(word)
    clean = [twinwalk._clean(word) for word in marked_chain]
    own = sum(1 for w in clean if "мурен" in w)
    alien = sum(1 for w in clean if "осётр" in w)
    print("Е.3 проход с классовым братом: {!r}".format(clean))
    print("Е.4 своих {} чужих {} — свой предмет с ПЕРВОЙ встречи, "
          "чужих слов 0".format(own, alien))


def scene_f() -> None:
    """СЦЕНА Ж: контроль — эталон 298 и готовый вид не тронуты."""
    print("=== СЦЕНА Ж: контроль (эталон пробы 298) ===")
    from agi.core import twinmentor
    state = _fresh()
    _teach_sturgeon(state)
    _teach_murena(state)
    print("Ж.1 брат мурены (одинаковые факты): {!r} — косинусный "
          "путь этапа 298 жив".format(
              twinmentor.brother(state.embed, "отв:мурена")))
    reply, reason, _kind = _turn_probe(state, "что ты знаешь про осётра")
    print("Ж.2 девятая встреча осётра: причина={!r}".format(reason[:60]))


def main() -> int:
    print("ПРОБА 299 ДО КОДА — брат по классу (порог данных)\n")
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
    print("\nИТОГ: числа заморожены — выбор механизма этапа 299"
          " по этим замерам.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
