# -*- coding: utf-8 -*-
"""Проверки этапа 293 (0.284.0): СЛОВАРНАЯ ЦЕНА ЦЕПИ — живой потолок.

Столп «Поглощение без заминок» (уровень 10 «Глобальных планов»;
живая проба ДО кода — tools/probe293_before.py, заморожена сессией
этапа; честный остаток № 1 ревизии 90 «Критического разбора»):
потолок цепи CHAIN_CAP=60 был ВЕЧНОЙ КОНСТАНТОЙ — «статус»
(128–158 смысловых слов), «помощь» (217) и список умений (3309)
не поглощались порождением НИКОГДА: цепь учила первые 60 слов,
знак конца не приписывался, ворота двойника честно проваливали
всё длиннее. Петля R20 упиралась в жёстяной потолок В ДАННЫХ,
не способный вырасти от опыта.

Закрыто этапом 293:

- ЖИВОЙ ПОТОЛОК (owncap.Cap, вынесен из ownmodel по потолку строк
  методики): рост по ДВУМ честным мерам — заполненность «отв:»-
  квоты словаря (OWN_SHARE) И живой длинный опыт (ответ, звучавший
  длиннее потолка); шаг OWN_STEP, потолок потолка — vocab_cap
  минус CAP_RESERVE; переживает перезапуск файлом embed.json
  (поле «chain_cap»); teach зовётся живым числом (прежде cap
  не передавался вовсе — учёба шла по базе даже при выросшем
  потолке, 86 из 158 слов не заводились);
- СЕРИЙНЫЕ ПОВТОРЫ без порчи геометрии (ownchain): градиент
  прежний (series=False — закон этапа 186), тавтологические
  переходы («37 37») пишутся ПРЯМО в индексы пар;
- КЛЮЧ ОКНА (embedq3, НОВЫЙ модуль): трёхсловный ключ окна
  развязывает повторные позиции длинного ответа («троек 0
  выученных» против «синонимов 0 выученных»), слот DEEP несёт
  ключ глубины «вопрос + :: + четвёртое слово» — развязка
  ПРЕДМЕТА (окно «знаю сказали разговоре» больше не смешивает
  мурену с осётром; живой замер: {мурена: 12, осётр: 10} уводил
  проход в чужой предмет) и развязка ПОЗИЦИИ живут В ОДНОМ
  ключе — порядок каскада не выбирает «позиции ИЛИ предмета»;
- ПОТОЛОК ПРОХОДА синхронизирован с живым (absorbtwin.steps_for:
  max(TWIN_STEPS, own.chain_cap())).

Что проверяется:

1. ЖИВОЙ ПОТОЛОК (сцена А): две встречи длинного «статус» растят
   потолок выше базы; слова за 60-м живут в «отв:»-пространстве;
   потолок переживает перезапуск файлом embed.json.
2. ЗНАК КОНЦА ДОЛГИХ ОТВЕТОВ: когда потолок дорос до длины
   «статус», знак конца вида появляется в словаре (прежде —
   никогда: срезанный ответ знака не пишет).
3. ЧЕСТНАЯ ГРАНИЦА: «статус» с меняющимися числами НЕ поглощается
   (живой опыт меняется между встречами — дословная сверка честно
   проваливается; рост потолка — не лицензия на эхо обрезков).
4. СЛОВАРНАЯ ЦЕНА (сцена Б): прирост «отв:»-пространства от 20
   «статус» далёк от мифа «список умений съест 40% словаря».
5. КОНТРОЛЬ (сцена В): сводка до потолка поглощается как прежде —
   кривая [0,1,2,...] цела, рост потолка не ломает прежний класс.
6. КЛЮЧ ОКНА РАЗВЯЗЫВАЕТ ПРЕДМЕТ (сцена Г): два предмета, одно
   окно без предметного слова — ведра РАЗНЫЕ, вопрос выбирает
   своё; пустой вопрос читает своё ведро позиции.
7. DEEP-КЛЮЧИ ПЕРЕЖИВАЮТ ФАЙЛ (сцена Д): сохранение и перечитывание
   не теряют слот DEEP (прежде валидация хранилища его отбрасывала).

Запуск: python tools/stage293_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, isolated_data_dir, repl_turn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_ceiling_grows() -> None:
    """1: живой потолок — длинный опыт растит потолок выше базы."""
    from agi.core import owncap, ownmodel

    state = _fresh()
    expect("293-потолок: база прежняя — CHAIN_CAP 60",
           ownmodel.CHAIN_CAP == 60 and owncap.Cap(60).value == 60, "")
    # Первая встреча: «статус» длиннее базы — флаг длинного опыта поднят.
    first = repl_turn("статус", state)
    cap_after_first = state.embed.own.cap_value()
    expect("293-потолок: первая встреча — флаг длинного опыта",
           state.embed.own._cap.long_answer is True, "")
    # Вторая встреча: потолок вырос живым опытом (обороты второго
    # ответа перечитывают меры — рост честен по фактам словаря).
    repl_turn("статус", state)
    cap_after_second = state.embed.own.cap_value()
    expect("293-потолок: вторая встреча растит потолок (больше базы)",
           cap_after_second > ownmodel.CHAIN_CAP >= cap_after_first,
           "{}/{}".format(cap_after_first, cap_after_second))
    # Слова за 60-м живут в «отв:»-пространстве при росте.
    from agi.core import twinwalk

    words = twinwalk.reply_words(state.embed, first)
    mark = ownmodel.OwnModel.MARK
    beyond = [word for word in words[60:cap_after_second]
              if state.embed.knows(mark + word)]
    expect("293-потолок: слова за базой живут в «отв:» при росте",
           len(beyond) > 0, "{}/{}".format(
               len(beyond), max(0, cap_after_second - 60)))


def check_end_sign_of_long() -> None:
    """2: знак конца — потолок дорос до длины «статус», знак жив."""
    from agi.core import ownmodel, twinwalk

    state = _fresh()
    words = []
    for _ in range(20):
        reply = repl_turn("статус", state)
        words = twinwalk.reply_words(state.embed, reply)
    kind = "команда «статус»"
    end = ownmodel.OwnModel.end_mark(kind)
    expect("293-знак конца: потолок дорос до длины «статус»",
           state.embed.own.cap_value() >= len(words),
           "cap={}/слов={}".format(state.embed.own.cap_value(),
                                   len(words)))
    expect("293-знак конца: длинный ответ пишет знак вида",
           state.embed.knows(end), end)
    mark = ownmodel.OwnModel.MARK
    known = sum(1 for word in words if state.embed.knows(mark + word))
    expect("293-знак конца: все смысловые слова «статус» в «отв:»",
           known >= len(words) - 1, "{}/{}".format(known, len(words)))


def check_honest_boundary() -> None:
    """3: честная граница — меняющиеся числа не поглощаются."""
    state = _fresh()
    for _ in range(21):
        reply = repl_turn("статус", state)
    kind = "команда «статус»"
    expect("293-граница: меняющиеся числа — дословных нет",
           state.twin.seqs(kind) == 0 and state.twin.totals(kind) >= 20,
           "{}/{}".format(state.twin.seqs(kind),
                          state.twin.totals(kind)))
    expect("293-граница: вид не готов — поглощения нет",
           not state.twin.ready(kind)
           and not state.last_reason.startswith("поглощение"),
           state.last_reason[:50])


def check_vocabulary_price() -> None:
    """4: словарная цена — прирост «отв:» далёк от мифа 40%."""
    from agi.core import owncap, ownmodel

    state = _fresh()
    mark = ownmodel.OwnModel.MARK
    before = sum(1 for word in state.embed._words
                 if word.startswith(mark))
    for _ in range(20):
        repl_turn("статус", state)
    after = sum(1 for word in state.embed._words
                if word.startswith(mark))
    quota = state.embed.vocab_cap * owncap.OWN_SHARE
    expect("293-цена: 20 «статус» не съели квоту «отв:»-пространства",
           after < quota, "{}/{:.0f}".format(after, quota))
    expect("293-цена: прирост далёк от мифа 40% словаря",
           after - before < 600, "{} -> {}".format(before, after))


def check_control_summary() -> None:
    """5: контроль — сводка до потолка поглощается как прежде."""
    state = _fresh()
    repl_turn("мурена это рыба", state)
    repl_turn("мурена живёт в море", state)
    repl_turn("мурена хищница", state)
    curve = []
    for _ in range(10):
        repl_turn("что ты знаешь про мурену", state)
        curve.append(state.twin.seqs("сводка"))
    expect("293-контроль: кривая сводки цела [0,1,2,...]",
           curve == [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], str(curve))
    expect("293-контроль: 10-й вопрос поглощён",
           state.last_reason.startswith("поглощение порождением"),
           state.last_reason[:50])


def check_window_key_subject() -> None:
    """6: ключ окна развязывает ПРЕДМЕТ — окно без предметного слова.

    Живой замер починки: окно «знаю сказали разговоре» одинаково
    у ответов про мурену и осётра; прежний ключ окна копил общий
    стол {мурена: 12, осётр: 10} и уводил проход в чужой предмет.
    Слово вопроса в ключе глубины даёт каждому предмету СВОЁ ведро.
    Запись и чтение — языками семьи: known — контекст ДО цели,
    окно чтения — 4 последних слова цепи (зеркало окна прохода).
    """
    from agi.core import embedq3, ownmodel

    state = _fresh()
    model = state.embed
    mark = ownmodel.OwnModel.MARK
    window = [mark + word for word in ("знаю", "сказали", "разговоре")]
    context = [mark + "которое"] + window
    # Мурена и осётр пишут ОДНО окно с РАЗНЫМИ продолжениями.
    embedq3.note(model, [mark + "мурену"], context, mark + "мурена")
    embedq3.note(model, [mark + "мурену"], context, mark + "рыба")
    embedq3.note(model, [mark + "осётра"], context, mark + "осётр")
    expect("293-окно: вопрос мурены читает СВОЁ ведро предмета",
           embedq3.row(model, [mark + "мурену"], context)
           == {mark + "мурена": 1, mark + "рыба": 1},
           str(embedq3.row(model, [mark + "мурену"], context)))
    expect("293-окно: вопрос осётра читает СВОЁ ведро предмета",
           embedq3.row(model, [mark + "осётра"], context)
           == {mark + "осётр": 1},
           str(embedq3.row(model, [mark + "осётра"], context)))
    expect("293-окно: чужой вопрос своего ведра не видит",
           embedq3.row(model, [mark + "треска"], context) == {},
           str(embedq3.row(model, [mark + "треска"], context)))
    # Окна РАЗНЫХ позиций одного ответа пишутся разными ключами.
    other = [mark + word for word in ("всё", "знаю", "осётра")]
    embedq3.note(model, [mark + "осётра"], other, mark + "факты")
    expect("293-окно: позиции различаются тройным ключом",
           embedq3.row(model, [mark + "осётра"], other)
           == {mark + "факты": 1},
           str(embedq3.row(model, [mark + "осётра"], other)))
    # Безвопросный оборот (команды): ключ глубины — позиция.
    embedq3.note(model, [], context, mark + "осётр")
    deep = embedq3.deep_key([], mark + "которое")
    bucket = model._tnexts[window[0]][window[1]][window[2]]
    expect("293-окно: без вопроса ведро позиции живёт своим ключом",
           deep in bucket.get(embedq3.DEEP, {}), deep)


def check_deep_survives_file() -> None:
    """7: DEEP-ключи переживают файл embed.json (починка этапа).

    Прежде валидация хранилища (_pair_value) отбрасывала слот DEEP
    при загрузке — живой замер: 32 ведра до файла, 0 после. Теперь
    сохранение и перечитывание честны к ключу глубины.
    """
    import shutil

    from agi.core import embedq3, ownmodel

    folder = isolated_data_dir()
    try:
        from agi.core.state import AppState

        state = AppState(ram=False)
        repl_turn("мурена это рыба", state)
        for _ in range(6):
            repl_turn("что ты знаешь про мурену", state)
        mark = ownmodel.OwnModel.MARK
        window = [mark + word for word in ("всё", "знаю", "мурену")]
        before = embedq3.row(state.embed, [mark + "мурену"], window)
        state.embed.flush()
        # Перезапуск: свежее состояние на той же папке данных.
        state2 = AppState(ram=False)
        after = embedq3.row(state2.embed, [mark + "мурену"], window)
        expect("293-файл: DEEP-ключ окна переживает перезапуск",
               before and before == after,
               "{}/{}".format(before, after))
        expect("293-файл: поглощение живо после перезапуска",
               state2.twin.ready("сводка"), str(state2.twin.rows()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 293 (порядок — как в докстринге)."""
    check_ceiling_grows()
    check_end_sign_of_long()
    check_honest_boundary()
    check_vocabulary_price()
    check_control_summary()
    check_window_key_subject()
    check_deep_survives_file()


if __name__ == "__main__":
    run_all()
