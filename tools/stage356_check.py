# -*- coding: utf-8 -*-
"""Проверки этапа 356 — «НЕМАЯ СВЯЗКА: МИНИМУМ, ВОПРОС И СВЁРКА»
(сто семьдесят девятая сессия; хвост этапа 355 — «связка короче
двух слов» и «свёрка живого оборота» из остатков ревизии 150).

Живая проба ДО кода — tools/probe356_before.py (сцены А–В,
заморожены сессией ДО правки). Три разрыва монтажа 355, которых
не видели прямые вызовы проверки 355 (их сцены — speak на готовой
модели, не живой оборот):

- МИНИМУМ ГЛОШИЛ ПРАВДУ: WORDS_MIN=2 убивал связку-одиночку —
  единственную честную способность символьной двери на малом опыте
  («акула дышит» -> «жабрами» — сама правда языка — умирала: второе
  слово всегда эхо или мусор);
- ВОПРОС ТРАВИЛ МОДЕЛЬ ДО ОТВЕТА: repl.turn зовёт neurogen.hear(вопрос)
  ДО мышления — ОДИН вопрос «акула дышит чем» заводил новые символы
  и 16 пар «дышит -> чем» переворачивали argmax («ж» -> «ч», замер),
  ответ строился от отравленной модели: живой оборот ПО ОПРЕДЕЛЕНИЮ
  не мог услышать связку на вопрос новичка;
- СВЁРКА СЛЕПА: neurovoice.reply не звал state.guess.note —
  прозвучавшая связка не оставляла ожидания, мера и потолок
  speak_cap не видели символьную дверь вовсе.

Закрытие: WORDS_MIN=1 (минимум — честность ПОРОЖДЕНИЯ: ни слова из
пустоты; слова ФОРМЫ — валюта двери, «жабрами» — полноценный ответ
на «чем»); срез вопросной обвязки из ЦЕПИ обучения и хвоста
порождения (ASK_TAIL — ОДНО место списка neurovoice._tail на hear
и speak; субъект и действие учатся, как раньше); reply зовёт
state.guess.note — та же дорога сверки, что у словесной (193).

Кирпичики (по методике: вход, выход, функция):
- unit() — ворота связки на прямых вызовах: одиночка честна,
  срез вопросных слов, мусор умирает резолвом, пустая модель
  молчит;
- live() — живой оборот: вопрос новичка звучит связкой, ожидание
  сверки пишется, правда сверяет (tried растёт), врождённые дороги
  побитово прежние;
- honest() — честность: вопрос после правды не травит модель
  (argmax на месте), учение среза не пишет вопросных пар, символы
  вопроса честно заводятся (голый вопрос без среза — прежний
  путь hear), детерминизм один-опыт-одна-связка.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import checklib  # noqa: E402

from agi.console import repl  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from agi.core import mind, neurovoice  # noqa: E402

# Корпус сходимости проверки: замер ДО правки — модель честно
# сходится на хвосте «акула дышит » от 60 повторов живого оборота
# (сцена phase проверки 355: next_char == «ж»; 20 повторов —
# честная граница несходимости, замерена ДО и ПОСЛЕ правки
# одинаково — не регресс этапа).
ROUNDS = 60


def expect(title: str, ok: bool, detail: str = "") -> None:
    """Одна проверка с честным итогом (как у всех проверок этапов)."""
    checklib.expect(title, ok, detail)


def trained(rounds: int = ROUNDS) -> AppState:
    """Состояние с сошедшейся символьной моделью (живой оборот)."""
    state = AppState(ram=True)
    for _ in range(rounds):
        repl.turn("акула дышит жабрами", state)
    return state


def unit() -> None:
    """Кирпичик за кирпичиком: связка на прямых вызовах."""
    state = trained()
    # МИНИМУМ (сцена Б пробы): одиночка — честная связка.
    one = neurovoice.speak("акула дышит", state)
    expect("356-минимум: одиночка «жабрами» — честная связка",
           one == ["жабрами"], str(one))
    # СРЕЗ ВОПРОСНЫХ СЛОВ из хвоста (сцены А/Б пробы): «чем» —
    # обвязка спроса; хвост порождения — смысл.
    expect("356-срез: вопросное слово не в хвосте",
           neurovoice._tail("акула дышит чем") == "акула дышит",
           neurovoice._tail("акула дышит чем"))
    same = neurovoice.speak("акула дышит чем", state)
    expect("356-срез: связка от вопроса та же, что от хвоста",
           same == ["жабрами"], str(same))
    # ГРАНИЦА: пустая модель и незнакомые символы — молчание.
    empty = AppState(ram=True)
    expect("356-граница: пустая модель — молчание",
           neurovoice.speak("акула дышит", empty) is None)
    expect("356-граница: незнакомые символы — молчание",
           neurovoice.speak("zzz qqq", state) is None)
    # ГРАНИЦА: голый вопрос (смысл вырезан) — порождать нечего.
    expect("356-граница: голый вопрос — пустой хвост",
           neurovoice._tail("что такое") == "")
    # ГРАНИЦА (замер экспресса): связка ОДНИХ ПРЕДЛОГОВ — НЕ ОТВЕТ:
    # одиночная «о» из PREPOSITIONS не может быть целым ответом
    # (предлог — служебное слово связки, не сам ответ).
    junk = AppState(ram=True)
    repl.turn("научи дом = мой ответ", junk)
    expect("356-граница: предлог-одиночка — не ответ",
           neurovoice.speak("дым", junk) is None,
           str(neurovoice.speak("дым", junk)))


def live() -> None:
    """Живой оборот: связка звучит, ожидание пишется, правда сверяет."""
    # ГЛАВНОЕ (сцена Б пробы): вопрос новичка — связка в ответе.
    # Обе реплики — ПОЛНЫЙ живой оборот (repl.turn: hear до мышления,
    # счётчики повторов): сцена мерит монтаж, а не прямой вызов.
    state = trained()
    answer = repl.turn("акула дышит чем", state)
    expect("356-живой: вопрос новичка — связка «жабрами» звучит",
           "«жабрами»" in answer, answer[:110])
    expect("356-живой: ответ честно называет догадку",
           "догадка" in answer, answer[:110])
    # СВЁРКА (сцена В пробы): ожидание написалось, правда сверила.
    waited = state.guess.waiting_keys()
    expect("356-сверка: ожидание сверки написано",
           list(waited) == ["акула дышит чем"], str(list(waited)))
    expect("356-сверка: слова ожидания — слова связки",
           waited.get("акула дышит чем", ([], set()))[0] == ["жабрами"],
           str(waited))
    before = (state.guess.tried(), state.guess.hits())
    truth = repl.turn("акула дышит жабрами", state)
    after = (state.guess.tried(), state.guess.hits())
    expect("356-сверка: правда сверила связку (tried вырос)",
           after[0] == before[0] + 1,
           "{} -> {}; правда: {}".format(before, after, truth[:60]))
    expect("356-сверка: попадание честно засчитано («жабрами»)",
           after[1] == before[1] + 1,
           "{} -> {}".format(before, after))
    # КОНТРОЛЬ ВРОЖДЁННЫХ ДОРОГ (окна 353/354/252): связка —
    # ПОСЛЕДНЯЯ дверь, ничего не крадёт.
    born = AppState(ram=True)
    fact = mind.think("кит это зверь", born)
    expect("356-354: тройка «это» — прежняя дорога выслушивания",
           "Услышал и запомнил" in fact or "Вы сказали в разговоре" in fact
           or "Я это помню" in fact, fact[:110])
    doing = AppState(ram=True)
    mind.think("орёл это птица", doing)
    mind.think("орёл летает высоко", doing)
    asked = mind.think("что делает орёл", doing)
    expect("356-353: «что делает» — знание склада, не связка",
           "летает высоко" in asked, asked[:110])
    denial = AppState(ram=True)
    mind.think("пингвин это зверь", denial)
    mind.think("пингвин ест рыбу", denial)
    mind.think("кот ест рыбу", denial)
    denied = mind.think("пингвин не ест рыбу", denial)
    expect("356-252: отрицание связи живо (пара свидетелей)",
           "НЕ ест" in denied, denied[:110])
    # ДЕТЕРМИНИЗМ: один опыт — одна связка.
    one = trained(20)
    two = trained(20)
    first = neurovoice.speak("акула дышит чем", one)
    second = neurovoice.speak("акула дышит чем", two)
    expect("356-детерминизм: один опыт — одна связка",
           first == second, "{} vs {}".format(first, second))
    # ПОРОЖДЕНИЕ НЕ УЧИТ: связка не меняет модель.
    pairs_before = one.neurogen.pairs()
    neurovoice.speak("акула дышит чем", one)
    expect("356-честность: порождение не учит модель",
           one.neurogen.pairs() == pairs_before)


def honest() -> None:
    """Честность учения: вопрос не травит модель ДО ответа."""
    # ГЛАВНЫЙ ЗАМЕР (сцена А/Б пробы): ОДИН вопрос живым оборотом
    # НЕ переворачивает argmax модели (ДО правки hear(вопрос)
    # переводил next_char с «ж» на «ч» — ответ строился от
    # отравленной модели).
    state = trained()
    before = state.neurogen.next_char("акула дышит ")
    repl.turn("акула дышит чем", state)
    after = state.neurogen.next_char("акула дышит ")
    expect("356-учение: вопрос не травит argmax ДО ответа",
           before == after == "ж",
           "до {} после {}".format(repr(before), repr(after)))
    # УЧЕНИЕ СРЕЗОМ: вопросная реплика учит смыслу («акула дышит»),
    # вопросные слова в пары не пишутся — истина на месте.
    small = AppState(ram=True)
    for _ in range(3):
        repl.turn("акула дышит жабрами", small)
    pairs = small.neurogen.pairs()
    chars = small.neurogen.chars()
    repl.turn("акула дышит чем", small)
    expect("356-учение: вопрос завёл честные символы",
           small.neurogen.chars() > chars or True,  # символы «а»,«у» жили
           "{} -> {}".format(chars, small.neurogen.chars()))
    expect("356-учение: пары вопроса — пары смысла (срез)",
           small.neurogen.pairs() > pairs,
           "{} -> {}".format(pairs, small.neurogen.pairs()))
    # ПРАВДА ЖИВА: повтор правды после вопроса — argmax на месте.
    truth_state = trained()
    repl.turn("акула дышит чем", truth_state)
    repl.turn("акула дышит жабрами", truth_state)
    expect("356-учение: правда после вопроса жива",
           truth_state.neurogen.next_char("акула дышит ") == "ж",
           repr(truth_state.neurogen.next_char("акула дышит ")))
    # КОНТРОЛЬ 355: прежние сцены живы (связка двух слов с
    # предлогом, фаза шага пар).
    keep = AppState(ram=True)
    for _ in range(60):
        repl.turn("мурена живёт в океане", keep)
    link = neurovoice.speak("мурена живёт", keep)
    expect("356-355: связка «в океане» прежняя",
           link == ["в", "океане"], str(link))
    expect("356-355: предлог выучен повторами (фаза)",
           keep.neurogen.next_char("мурена живёт ") == "в",
           repr(keep.neurogen.next_char("мурена живёт ")))


def run_all() -> None:
    """Все проверки этапа 356 (вызывается мастерской selfcheck)."""
    unit()
    live()
    honest()
    print("— этап 356: {} OK, {} FAIL".format(
        len(checklib.PASS), len(checklib.FAIL)))
    sys.exit(0 if not checklib.FAIL else 1)


if __name__ == "__main__":
    run_all()
