#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЖИВАЯ ПРОБА ДО КОДА — этап 297, «ЯРУС СМЫСЛА» (столп «Поглощение
без заминок», уровень 10 планов; движение глубокого разрыва ревизии
85 «Критического разбора», подтверждённого живыми ревизиями 93–94:
порождающее ядро — каскад таблиц ТОЧНЫХ встреч, обобщение субстрата
(этап 197) живёт в догадках, но НЕ в главном пути порождения —
проход двойника twinwalk).

Методика ревизий: анализ не доверяет записям и мерит ФАКТИЧЕСКОЕ
поведение живого оборота ДО правок. Никаких правок кода: только
замер. Итог — замороженные числа для выбора механизма этапа 297.

ВОПРОС ПРОБЫ: где проход двойника реально упирается в ТУПИК таблиц
(все пять этажей каскада молчат), и есть ли у субстрата смысловой
материал, чтобы тупик пройти. Ревизия 94 назвала кандидата: «ярус
смысла нужен для СЫРЫХ тем, где таблицы молчат» (тупиков
на параллельных структурах нет). Замер:

- СЦЕНА А (параллельная структура, СЫРОЙ предмет): осётр поглощен
  (8 встреч сводки), мурена выучена, НЕ спрошена ни разу. Первая
  встреча «что ты знаешь про мурену» — проход идёт шаблоном осётра:
  ГДЕ предмет расходится, есть ли тупики. Кривая встреч 2–4:
  когда поглощение берёт работу (честная цена сырого предмета).
- СЦЕНА Б (СЫРАЯ ТЕМА — девственная структура): мурена выучена
  в чистом состоянии (никаких сводок не звучало ВООБЩЕ). Первая
  встреча «что ты знаешь про мурену» — где таблицы молчат,
  и есть ли у тупиковых окон смысловой материал (соседи).
- СЦЕНА В (контроль): осётр поглощен, девятая встреча — проход
  воспроизводит ответ по корню, тупиков нет.
- СЦЕНА Д (маршрут формы, сырой предмет): «расскажи о мурене»
  при поглощённом осётре — честен ли маршрут понимания (чей
  предмет звучит, звался ли routed_taken вообще).
- СЦЕНА Е (карточка-хранилище при смене предмета): чьи слова
  в карточке вида «сводка» после смены предмета — материал
  копилки голоса (остаток № 2 ревизий 87+91+92).

Каждый шаг прохода логируется шпионом на twinwalk._chain_ranked
(подмена в живом обороте REPL, снятие после): окно, вопрос, какой
этаж ответил, тупик ли, топ кандидатов. Так видно не только ЧТО
проход сказал, но и ПОЧЕМУ — какой этаж вёл (и какой молчал).

Запуск: python tools/probe297_before.py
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


def _floor_of(model, window, ask, chain) -> str:
    """Какой этаж каскада ответил на окно (зеркало twinwalk, только замер)."""
    from agi.core import embedpair, embedq, embedq3

    prev = window[-2] if len(window) > 1 else None
    last = window[-1]
    chain_window = (chain if chain is not None else window)[-4:]
    if embedq3.row(model, ask, chain_window,
                   repeat=embedq3.window_repeat(chain or window)):
        return "q3-окно"
    if prev and embedq.row(model, ask, prev, last):
        return "q-вопросный"
    if prev and embedpair.row(model, prev, last):
        return "pair-парный"
    if model._nexts.get(last, {}):
        return "nexts-преемники"
    if model._follows.get(last, {}):
        return "follows-продолжения"
    return "ТУПИК"


class _Spy:
    """Лог вызовов _chain_ranked: окно, этаж, тупик, топ кандидатов."""

    def __init__(self, model_kind_state):
        self.log = []
        self._state = model_kind_state
        self._orig = None

    def start(self):
        from agi.core import twinwalk

        self._orig = twinwalk._chain_ranked
        spy = self

        def wrapped(model, window, ask=None, chain=None):
            ranked = spy._orig(model, window, ask, chain)
            floor = ("МОЛЧАНИЕ" if not ranked else
                     _floor_of(model, window, ask, chain))
            spy.log.append({
                "window": list(window), "ask": list(ask or []),
                "floor": floor, "dead": not ranked,
                "top": [word for word in ranked[:4]],
            })
            return ranked

        twinwalk._chain_ranked = wrapped

    def stop(self):
        from agi.core import twinwalk

        twinwalk._chain_ranked = self._orig


def _meetings(state, phrase, count, spy):
    """Живые встречи с логом прохода; возвращает ответы."""
    replies = []
    for _ in range(count):
        spy.start()
        try:
            replies.append(repl_turn(phrase, state))
        finally:
            spy.stop()
    return replies


def _print_walk(log, title):
    print("{}: {} шагов, тупиков {}".format(
        title, len(log), sum(1 for row in log if row["dead"])))
    for row in log:
        mark = "Тупик" if row["dead"] else row["floor"]
        window = " ".join(row["window"])
        ask = " ".join(row["ask"]) or "-"
        print("  [{}] окно={!r} ask={!r} топ={!r}".format(
            mark, window, ask, row["top"]))


def scene_a() -> None:
    """СЦЕНА А: параллельная структура, сырой предмет (осётр жив)."""
    print("=== СЦЕНА А: сырой предмет при живом шаблоне ===")
    state = _fresh()
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    spy = _Spy(state)
    reply = _meetings(state, "что ты знаешь про мурену", 1, spy)[0]
    print("А.1 ответ ветви: {!r}".format(reply))
    print("А.2 готовность вида: {}".format(state.twin.ready("сводка")))
    _print_walk(spy.log, "А.3 проход")
    from agi.core import twinwalk

    walked = twinwalk.walk(
        state.embed, state.twin.tail("сводка"),
        state.embed.own.ask_words())
    print("А.4 слова прохода (после учёбы): {!r}".format(walked))
    # Кривая сырого предмета: когда поглощение берёт работу (встречи 2-4).
    spy2 = _Spy(state)
    for meeting in range(2, 5):
        reply = _meetings(state, "что ты знаешь про мурену", 1, spy2)[0]
        taken = "поглощение" if "поглощение" in reply else "ветвь"
        seqs, totals = state.twin.rows().get("сводка", {}).get(
            "seqs", 0), state.twin.rows().get("сводка", {}).get(
            "totals", 0)
        print("А.5.{} встреча {}: склад={}/{} ответ={!r}".format(
            meeting, taken, seqs, totals, reply[:60]))
    deads = [row for row in spy2.log if row["dead"]]
    print("А.6 тупиков на встречах 2-4: {} из {} шагов".format(
        len(deads), len(spy2.log)))
    for row in deads:
        print("    тупик: окно={!r} ask={!r}".format(
            row["window"], row["ask"]))
    # Материал смысла: соседи предметов в «отв:»-пространстве.
    _subject_material(state)


def _subject_material(state) -> None:
    """Смысловой материал ПРЕДМЕТНЫХ позиций (для дизайна яруса смысла).

    Замеряет три вещи на состоянии сцены А (осётр поглощён,
    мурена выучена и опрошена):
    1. Соседи ли «отв:мурена» и «отв:осётра» в «отв:»-пространстве
       (косинус входных векторов, пороги публичных соседей);
    2. Что говорит СКРЫТЫЙ СЛОЙ субстрата на предметном окне
       прохода ([ask, всё, знаю]): очки кандидатов — мурена
       против осётра (обучаемое предсказание против таблиц);
    3. Есть ли у «отв:мурена» продолжения в таблицах прохода
       (nexts/follows) — материал шестого этажа.
    """
    model = state.embed
    print("А.7 материал смысла предметных позиций:")
    for word in ("отв:мурена", "отв:осётра"):
        index = model._vocab.get(word)
        if index is None:
            print("    слова {!r} нет в словаре".format(word))
            continue
        meets = sum(model._follows.get(word, {}).values())
        own = model._vec_in[index]
        norm = math.sqrt(sum(one * one for one in own))
        near = []
        if meets >= model.meaning_meet and norm >= model.min_norm:
            for other_index, other in enumerate(model._words):
                if other_index == index or not other.startswith("отв:"):
                    continue
                row_vec = model._vec_in[other_index]
                row_norm = math.sqrt(sum(one * one for one in row_vec))
                if row_norm < model.min_norm:
                    continue
                dot = sum(one * two for one, two in zip(own, row_vec))
                near.append((dot / (norm * row_norm), other))
            near.sort(key=lambda item: (-item[0], item[1]))
        print("    {!r}: встречи={} норма={:.3f} соседей={} топ={!r}".format(
            word, meets, norm, len(near), [w for _s, w in near[:3]]))
    # Очки скрытого слоя на предметном окне (живое предсказание субстрата).
    from agi.core import embedq3, twinwalk

    ask = state.embed.own.ask_words()
    window = (ask + ["отв:всё", "отв:знаю"])[-model.context:]
    hidden = model._trainer.hidden(model, window)
    print("    окно {!r} скрытый слой={}".format(
        window, "жив" if hidden is not None else "мёртв"))
    if hidden is not None:
        scored = []
        for word in model._words:
            if not word.startswith("отв:"):
                continue
            row = model._vec_out[model._vocab[word]]
            scored.append((sum(one * two for one, two in zip(hidden, row)),
                           word))
        scored.sort(key=lambda item: (-item[0], item[1]))
        print("    топ субстрата: {!r}".format(scored[:5]))
        print("    очки предметов: мурена={} осётра={} осётр={}".format(
            dict((w, s) for s, w in scored).get("отв:мурена"),
            dict((w, s) for s, w in scored).get("отв:осётра"),
            dict((w, s) for s, w in scored).get("отв:осётр")))
    # Таблицы прохода для предметных слов (материал шестого этажа).
    for word in ("отв:мурена", "отв:осётра"):
        print("    таблицы {!r}: nexts={} follows={}".format(
            word, sorted(model._nexts.get(word, {}).items())[:4],
            sorted(model._follows.get(word, {}).items())[:4]))


def scene_b() -> None:
    """СЦЕНА Б: сырая тема — девственная структура (сводок не было)."""
    print("=== СЦЕНА Б: сырая тема (девственная структура) ===")
    state = _fresh()
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    spy = _Spy(state)
    reply = _meetings(state, "что ты знаешь про мурену", 1, spy)[0]
    print("Б.1 ответ ветви: {!r}".format(reply))
    _print_walk(spy.log, "Б.2 проход")
    # Материал смысла: есть ли у слов тупиковых окон соседи в
    # «отв:»-пространстве и продолжения у соседей.
    _meaning_material(state, spy.log)


def scene_c() -> None:
    """СЦЕНА В: контроль — поглощённый предмет, девятая встреча."""
    print("=== СЦЕНА В: контроль (осётр поглощён) ===")
    state = _fresh()
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    spy = _Spy(state)
    replies = _meetings(state, "что ты знаешь про осётра", 1, spy)
    print("В.1 ответ: {!r}".format(replies[0]))
    _print_walk(spy.log, "В.2 проход")


def _marked_words(model, limit=40):
    """Живые слова «отв:»-пространства (векторная геометрия прохода)."""
    return [word for word in model._words if word.startswith("отв:")][:limit]


def _meaning_material(state, log) -> None:
    """Есть ли смысловой материал для тупиковых окон.

    Для каждого ТУПИКОВОГО окна: последнее слово, есть ли у него
    вектор, сколько у него соседей в «отв:»-пространстве (косинус
    входных векторов, пороги публичных соседей: meaning_meet
    и min_norm) и есть ли у соседей продолжения (nexts/follows).
    Это прямое измерение ПОЛУЧИТСЯ ЛИ у яруса смысла материал:
    сосед без продолжений ярусу бесполезен.
    """
    model = state.embed
    print("Б.3 материал смысла для тупиков:")
    marked = [word for word in model._words if word.startswith("отв:")]
    print("    слов в «отв:»-пространстве: {}".format(len(marked)))
    dead_windows = [row for row in log if row["dead"]]
    for row in dead_windows:
        last = row["window"][-1]
        index = model._vocab.get(last)
        if index is None:
            print("    окно {!r}: слова {!r} НЕТ в словаре".format(
                row["window"], last))
            continue
        meets = sum(model._follows.get(last, {}).values())
        own = model._vec_in[index]
        norm = math.sqrt(sum(one * one for one in own))
        near = []
        if meets >= model.meaning_meet and norm >= model.min_norm:
            for other_index, other in enumerate(model._words):
                if other_index == index or not other.startswith("отв:"):
                    continue
                row_vec = model._vec_in[other_index]
                row_norm = math.sqrt(sum(one * one for one in row_vec))
                if row_norm < model.min_norm:
                    continue
                dot = sum(one * two for one, two in zip(own, row_vec))
                near.append((dot / (norm * row_norm), other))
            near.sort(key=lambda item: (-item[0], item[1]))
            near = near[:5]
        print("    окно {!r}: слово={!r} встречи={} норма={:.3f} "
              "соседей={}".format(row["window"], last, meets, norm,
                                  len(near)))
        for score, other in near:
            conts = len(model._nexts.get(other, {})) or \
                len(model._follows.get(other, {}))
            print("        сосед {:.3f} {!r} продолжений {}".format(
                score, other, conts))


def scene_d() -> None:
    """СЦЕНА Д: маршрут ФОРМЫ ведёт сырой предмет к поглощённому виду.

    Осётр поглощён вопросами «что ты знаешь», форма «расскажи»
    записана его же tales-встречей (этап 295). Мурена ВЫУЧЕНА
    (два урока), но вопросной истории НЕТ. Вопрос «расскажи
    о мурене»: ключ вопроса мёртв — форма решает (embedform),
    врата знания живы (wordknown: уроки wrote факты) — маршрут
    ведёт к готовому виду, routed_taken отвечает ПРОХОДОМ БЕЗ
    СВЕРКИ (ответа ветви ещё нет). Замер: чей предмет звучит
    в ответе — спросили про мурену, а проход идёт по таблицам
    осётра (вопросные этажи мурены мертвы — истории нет).
    """
    print("=== СЦЕНА Д: маршрут формы, сырой предмет ===")
    state = _fresh()
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    # Форма «расскажи» пишется tales-встречей осётра (этап 295).
    reply_form = repl_turn("расскажи о осётре", state)
    print("Д.1 форма осётра (вопросная история жива): {!r}".format(
        reply_form[:70]))
    # Мурена выучена БЕЗ вопросов.
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    # ГЛАВНЫЙ ЗАМЕР: чей предмет в ответе маршрута.
    from agi.core import absorbtwin

    taken_calls = []
    orig_taken = absorbtwin.routed_taken

    def spy_taken(st, kind):
        result = orig_taken(st, kind)
        taken_calls.append(result)
        return result

    absorbtwin.routed_taken = spy_taken
    spy = _Spy(state)
    spy.start()
    try:
        reply = repl_turn("расскажи о мурене", state)
    finally:
        spy.stop()
        absorbtwin.routed_taken = orig_taken
    print("Д.2 ответ на «расскажи о мурене»: {!r}".format(reply))
    print("Д.3 routed_taken зван: раз={}, вернул {!r}".format(
        len(taken_calls),
        "текст" if taken_calls and taken_calls[0] else "None"))
    _print_walk(spy.log, "Д.4 проход маршрута")
    walked = [row for row in spy.log]
    subjects = [row["top"][0] for row in walked
                if row["top"] and ("мурен" in row["top"][0]
                                   or "осётр" in row["top"][0])]
    print("Д.5 предметные слова прохода: {!r}".format(subjects))
    print("Д.6 мурена в ответе: {} осётр в ответе: {}".format(
        "мурен" in reply.lower(), "осётр" in reply.lower()))


def scene_e() -> None:
    """СЦЕНА Е: карточка-хранилище при смене предмета (материал копилки).

    Мурена поглощена, осётр поглощается ПОСЛЕ неё — карточка вида
    «сводка» перезаписывается предметом КАЖДОЙ встречи (голос —
    эхо последнего ответа, этап 289). Замер: чьи слова и разрезы
    в карточке ПОСЛЕ осётра — и что прочитает поглощение мурены
    (маршрут routed_taken читает карточку ПОСЛЕДНЕЙ встречи ветви:
    чужой предмет в хранилище — кандидат потери поздних разрезов,
    ревизии 87+91+92).
    """
    print("=== СЦЕНА Е: карточка при смене предмета ===")
    state = _fresh()
    repl_turn("мурена — это рыба", state)
    repl_turn("мурена живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про мурену", state)
    card_murena = state.twin.voice("сводка")
    print("Е.1 после мурены: breaks={} слов карточки={}".format(
        card_murena.get("breaks"),
        [row.get("word") for row in card_murena.get("signs", {}).values()
         if isinstance(row, dict)][:4]))
    repl_turn("осётр — это рыба", state)
    repl_turn("осётр живёт в реке", state)
    for _ in range(MEETS):
        repl_turn("что ты знаешь про осётра", state)
    card_after = state.twin.voice("сводка")
    print("Е.2 после осётра: breaks={}".format(card_after.get("breaks")))
    words_after = [row.get("word") for row in
                   card_after.get("signs", {}).values()
                   if isinstance(row, dict)]
    print("Е.3 слова карточки: {!r}".format(words_after[:6]))
    murena_in = sum(1 for word in words_after
                    if word and "мурен" in word)
    osotr_in = sum(1 for word in words_after
                   if word and "осётр" in word)
    print("Е.4 мурены в карточке={} осётра={} — ПЕРЕЗАПИСЬ {}".format(
        murena_in, osotr_in,
        "ЖИВА (карточка ходит за последним предметом)"
        if osotr_in > 0 and murena_in == 0 else "нет"))


def main() -> int:
    print("ПРОБА 297 ДО КОДА — ярус смысла в каскаде двойника\n")
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    print()
    scene_e()
    print("\nИТОГ: числа заморожены — выбор механизма этапа 297"
          " по этим замерам.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
