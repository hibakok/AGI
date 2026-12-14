# -*- coding: utf-8 -*-
"""Проверки этапа 266: отрицание свойства живёт знанием.

Этап родила живая проба ДО кода (tools/probe266_before.py —
независимый анализ по коду и живому диалогу; честный остаток
ревизий 64–65): поправка человека — самый частый вид обратной
связи в живом обучении — у свойств не слышалась ВООБЩЕ (тот
же разрыв, что был у связей до этапа 252 и у троек до 251):
«море это вода» → «море синее» → «море не синее» — фраза падала
в оглядку знакомых слов, позитивный факт жил ВЕЧНО; отрицание
без позитивного («море не зелёное») умирало тоже.

Закрыто НОВЫМ модулем agi/core/predicatenegate.py (зеркало
relatenegate этапа 252): negation_sides — чистота срезом «не»
и позитивным разбором phrase_sides (один словарь чистоты на оба
слуха); гейт — свидетель предмета этапа 265; запись — ключ
«X не Y» видом «отрицание» (factkind.DENIAL), поправка убирает
позитив (счётчик «споры решены», летопись «поправка речью»);
вопрос свойства отвечает «не «синее»»; свидетель предмета видит
отрицательное знание. Подключение — одно место: predicatehear.
heard зовёт denied ДО позитивного слуха.

Здесь проверяется ПОВЕДЕНИЕ ПОСЛЕ правки (живые обороты реплики
через checklib.repl_learn — тот же путь, что у пользователя).

Что проверяется (все — на живом обороте, если не сказано иное):

1. ПОПРАВКА: «море не синее» при живом позитиве — позитив убран,
   отрицание записано, вопрос отвечает «не «синее»», счётчик
   «споры решены» вырос.
2. НОВОЕ: «море не зелёное» без позитивного — отрицание живёт
   само (отрицательное знание о мире честно).
3. ПОВТОР: второе «море не синее» — прямым фактом («помню»),
   двойной записи нет.
4. ГРУППА: «красное море не тёплое» — ключ-группа, не рваный.
5. СВИДЕТЕЛЬ ВИДИТ ОТРИЦАНИЕ: после «море не зелёное» предмет
   знаком — голое «море тёплое» пишется (знание через «не»).
6. ГЕЙТ: незнакомый предмет — прежний путь (фаззинг-мусор).
7. КОНТРОЛИ: оценка («кофе не вкусный» — мнение), связь-этап
   252 («пингвин не ест рыбу»), тройка-этап 251 («кит это не
   рыба») — прежние дороги, не свойство.
8. КИРПИЧИКИ ЧИСТЫ: negation_sides — чистый предикат (мусор —
   None, ничего не пишет); negative_tail — только ключи-отрицания.

Запуск: python tools/stage266_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, flat, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _say(phrase: str, state) -> str:
    """Живая реплика: ответ текстом (плоские строки для поиска)."""
    return flat(repl_learn(phrase, state)[0])


def check_correction() -> None:
    """1: поправка убирает позитив, вопрос отвечает отрицанием."""
    state = _fresh()
    _say("море это вода", state)
    _say("море синее", state)
    fixed = _say("море не синее", state)
    expect("266-поправка: позитив убран, отрицание записано",
           "поправку" in fixed.lower()
           and state.memory.get_fact("море синее") is None
           and state.memory.get_fact("море не синее") == "синее")
    expect("266-поправка: вид знания — отрицание",
           state.memory.kind("море не синее") == "отрицание")
    again = _say("море какое?", state)
    expect("266-поправка: вопрос отвечает «не синее»",
           "не «синее»" in again and "догадк" not in again.lower())


def check_new_negation() -> None:
    """2-3: отрицание без позитивного; повтор — прямым фактом."""
    state = _fresh()
    _say("море это вода", state)
    reply = _say("море не зелёное", state)
    expect("266-отрицание: без позитивного живёт само",
           "отрицание" in reply.lower()
           and state.memory.get_fact("море не зелёное") == "зелёное"
           and state.memory.kind("море не зелёное") == "отрицание")
    repeated = _say("море не зелёное", state)
    expect("266-повтор: прямым фактом, не двойной записью",
           "помню" in repeated.lower()
           and state.memory.get_fact("море не зелёное") == "зелёное")


def check_group_negation() -> None:
    """4: отрицание свойства группы — ключ-группа."""
    state = _fresh()
    _say("красное море это море", state)
    _say("красное море тёплое", state)
    reply = _say("красное море не тёплое", state)
    expect("266-группа: ключ-группа, не рваный субъект",
           state.memory.get_fact("красное море не тёплое") == "тёплое"
           and state.memory.get_fact("красное море тёплое") is None
           and state.memory.get_fact("красное не тёплое") is None
           and "поправку" in reply.lower())


def check_witness_sees_negation() -> None:
    """5: отрицательное знание знакомит предмет — свойство пишет."""
    state = _fresh()
    _say("море это вода", state)
    _say("море не зелёное", state)
    reply = _say("море тёплое", state)
    expect("266-свидетель: знание через «не» знакомит предмет",
           state.memory.get_fact("море тёплое") == "тёплое"
           and "Услышал свойство" in reply)


def check_gate_stays_honest() -> None:
    """6: незнакомый предмет — прежний путь."""
    state = _fresh()
    reply = _say("океан не синий", state)
    expect("266-гейт: незнакомый предмет — прежний путь",
           "отрицание" not in reply.lower()
           and state.memory.get_fact("океан не синий") is None)


def check_classic_arcs_intact() -> None:
    """7: контроли — оценка, связь-252, тройка-251."""
    view = _fresh()
    reply = _say("кофе не вкусный", view)
    expect("266-контроль: оценка — прежняя дорога (мнение)",
           "мнение" in reply.lower()
           and view.memory.get_fact("кофе не вкусный") is None)
    relate = _fresh()
    _say("пингвин это зверь", relate)
    _say("пингвин ест рыбу", relate)
    _say("кот ест рыбу", relate)
    denied = _say("пингвин не ест рыбу", relate)
    expect("266-контроль 252: отрицание связи — прежняя дорога",
           "НЕ ест" in denied
           and relate.memory.get_fact("пингвин не ест рыбу") == "рыбу"
           and relate.memory.get_fact("пингвин ест рыбу") is None)
    triple = _fresh()
    _say("кит это рыба", triple)
    removed = _say("кит это не рыба", triple)
    expect("266-контроль 251: отрицание тройки — прежняя дорога",
           "НЕ" in removed and triple.memory.get_fact("кит это рыба")
           is None and triple.memory.get_fact("кит это не рыба") is None)


def check_bricks_pure() -> None:
    """8: кирпичики чисты — разбор, хвост, ничего не пишет."""
    from agi.core import predicatenegate, predicatehear

    expect("266-разбор: отрицание узнаётся",
           predicatenegate.negation_sides("море не синее")
           == ("море", "синее"))
    expect("266-разбор: группа узнаётся группой",
           predicatenegate.negation_sides("красное море не тёплое")
           == ("красное море", "тёплое"))
    expect("266-разбор: «не» в голове — None (сдвиг)",
           predicatenegate.negation_sides("не море синее") is None)
    expect("266-разбор: тройка — None (дорога 251)",
           predicatenegate.negation_sides("кит это не рыба") is None)
    expect("266-разбор: оценка — None (мнение)",
           predicatenegate.negation_sides("кофе не вкусный") is None)
    expect("266-разбор: связь — None (дорога 252)",
           predicatenegate.negation_sides("пингвин не ест рыбу") is None)
    expect("266-разбор: вопрос — None",
           predicatenegate.negation_sides("море не синее?") is None)
    expect("266-хвост: ключ-отрицание читается",
           predicatenegate.negative_tail("море не синее", "море")
           == "синее")
    expect("266-хвост: позитивный ключ — None",
           predicatenegate.negative_tail("море синее", "море") is None)
    expect("266-хвост: чужой предмет — None",
           predicatenegate.negative_tail("море не синее", "океан") is None)
    state = _fresh()
    state.memory.set_fact("море это вода", "вода", "из разговора")
    before = sorted(state.memory.items())
    predicatenegate.negation_sides("море не синее")
    predicatenegate.negative_tail("море не синее", "море")
    predicatehear.subject_witness("море", state)
    expect("266-чистота: кирпичики ничего не пишут",
           sorted(state.memory.items()) == before)


def run_all() -> None:
    """Все проверки этапа 266 (живые обороты, ОЗУ-состояние)."""
    check_correction()
    check_new_negation()
    check_group_negation()
    check_witness_sees_negation()
    check_gate_stays_honest()
    check_classic_arcs_intact()
    check_bricks_pure()


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    if FAIL:
        raise SystemExit(1)
    print("stage266_check: все проверки пройдены")
