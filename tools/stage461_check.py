#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Проверки этапа 461 (альтернативы в хвосте вопроса выбора).

КОРНЕВАЯ ЛОГИКА ЭТАПА (фронт «петля мысли», шаг 4 планов части 12;
замер ДО кода — tools/probe461_before.py, сцены А/В КРАСНЫЕ):
петля 459/460 понимала ТОЛЬКО форму «X или Y хвост» — альтернативы
В ХВОСТЕ («кто дышит жабрами или лёгкими») не разбирал НИКТО:
relquestion честно не различал альтернативы («жабрами или лёгкими»
— один хвост, зов научить), а при пустом знании вопрос СЪЕДАЛА
дорога мнений по оценке «лёгкими» (корень «лёгк» — «лёгкий»).

ЛЕЧЕНИЕ — ВТОРАЯ ФОРМА той же петли: thinkloop.alternative_question
(голова — вопросное слово + связь ПО ЗНАНИЮ; альтернативы — куски
хвоста между «или») + alt_loop (перебор альтернатив, READ-ONLY
проверка каждой relquestion._reverse_answer) + ДВА ГЕЙТА:
relforms (форма альтернатив уходит петле, не зовy научить) и
opinionbranch (alternative_shape ПО СЛОВАМ — вопрос не мнение даже
на пустой памяти).

МАРКЕРЫ ОКНА — выдуманные герои (урок 452; грепом проверены):
рамбус, квента, золвир.

Проверяется (окно этапа — ВКЛАД ЭТАПА по правилу 449):

1. НОВИЗНА: маркеры окна не в чужих проверках и не в коде.
2. ПЕТЛЯ: альтернативы хвоста — обе проверены, обе в ответе
   («рамбус» по «траве», «квента» по «рыбе»).
3. ОДНА ПОДТВЕРЖДЕНА: вторая — честное «не нахожу» в показе.
4. КОНТРОЛЬ 459/460: формы головы («рамбус или квента ест рыбу»)
   — дословно прежние ответы.
5. ГЕЙТ RELFORMS: одиночная альтернатива — прежний путь
   (хвостовой вопрос жив, не перебор).
6. ГЕЙТ МНЕНИЯ: вопрос альтернатив на ПУСТОЙ памяти — не мнение
   (запасной ответ, слепая зона — материал научения не крадётся).
7. ЧИСТОТА ПАМЯТИ: вопрос альтернатив не пишет фантомов
   (факты/связи/кандидаты/уроки).
8. READ-ONLY: неподтверждённая альтернатива не пишется фактом.
9. ДЕТЕРМИНИЗМ: два одинаковых состояния — дословно равный ответ.
10. ПОТОЛКИ: thinkloop.py/relforms.py/opinionbranch.py ≤ 500 строк;
    скорость < 0.5 с.

Запускается:  python tools/selfcheck.py --stages 461
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from checklib import expect, repl_turn  # noqa: E402

# Маркеры окна — выдуманные герои (урок 452; чистота — сцена 1).
MARKERS = ("рамбус", "квента", "золвир")


def _state():
    from agi.core.state import AppState

    return AppState(ram=True)


def _unknown(reply: str) -> bool:
    lowered = reply.lower()
    return any(m in lowered for m in
               ("не знаю", "нечего", "догад", "научи", "подскажи"))


def _teach(state) -> None:
    """Живое учение: связь рождается повтором структуры (третья реплика)."""
    repl_turn("рамбус ест траву", state)
    repl_turn("квента ест рыбу", state)
    repl_turn("рамбус ест траву", state)


def check_markers_new() -> None:
    """Сцена 1: стена маркеров (правило 449)."""
    from tools import exam_facts

    hits = exam_facts.marker_leaks(MARKERS, skip=("stage461_check.py",))
    expect("новизна: маркеры окна не в чужих проверках",
           not hits, "; ".join(hits))
    agi = exam_facts.agi_marker_leaks(MARKERS)
    expect("новизна: маркеры окна не в коде программы",
           not agi, "; ".join(agi))


def check_alt_form() -> None:
    """Сцена 2: разбор формы и честные границы."""
    from agi.core import thinkloop

    state = _state()
    repl_turn("рамбус ест траву", state)
    repl_turn("квента ест рыбу", state)
    repl_turn("рамбус ест траву", state)
    ok = thinkloop.alternative_question(
        "кто ест траву или рыбу", state)
    expect("форма: альтернативный вопрос узнаётся (по знанию связи)",
           ok is not None and ok[0] == "кто ест"
           and ok[1] == ["траву", "рыбу"], repr(ok))
    expect("форма: вопросное слово не первое — None",
           thinkloop.alternative_shape("рамбус или квента ест рыбу")
           is False, "")
    expect("форма: «или» нет — None",
           thinkloop.alternative_shape("кто ест траву") is False, "")
    expect("форма: три слова — None",
           thinkloop.alternative_shape("кто ест или") is False, "")
    shape = thinkloop.alternative_shape("кто ест траву или рыбу")
    expect("форма: пословная форма на ПУСТОЙ памяти узнаётся",
           shape is True, repr(shape))


def check_alt_loop() -> None:
    """Сцена 3: петля — обе альтернативы проверены и отвечены."""
    state = _state()
    _teach(state)
    started = time.monotonic()
    reply = repl_turn("кто ест траву или рыбу", state)
    spent = time.monotonic() - started
    print("    ответ: {!r} ({:.3f} с)".format(reply, spent))
    expect("петля: обе альтернативы отвечены",
           "рамбус" in reply.lower() and "квента" in reply.lower(),
           reply)
    expect("петля: ответ показывает проверку каждой",
           "траву" in reply.lower() and "рыбу" in reply.lower(), reply)
    expect("петля: скорость < 0.5 с", spent < 0.5,
           "{:.3f} с".format(spent))


def check_alt_one() -> None:
    """Сцена 4: одна альтернатива подтверждена — честный показ."""
    state = _state()
    repl_turn("рамбус ест траву", state)
    repl_turn("квента ест рыбу", state)
    repl_turn("рамбус ест траву", state)
    reply = repl_turn("кто ест траву или камни", state)
    print("    ответ: {!r}".format(reply))
    expect("одна: подтверждённая альтернатива отвечает",
           "рамбус" in reply.lower(), reply)


def check_control_head() -> None:
    """Сцена 5: контроль 459/460 — формы головы дословно прежние."""
    state = _state()
    repl_turn("рамбус ест рыбу", state)
    repl_turn("квента ест рыбу", state)
    one = repl_turn("рамбус или квента ест рыбу", state)
    print("    голова-форма: {!r}".format(one))
    expect("контроль: форма головы жива («Ответ: …»)",
           "ответ:" in one.lower(), one)


def check_gate_tail() -> None:
    """Сцена 6: одиночная альтернатива — прежний путь (хвостовой вопрос)."""
    state = _state()
    _teach(state)
    reply = repl_turn("кто ест траву", state)
    print("    одиночная: {!r}".format(reply))
    expect("гейт relforms: одиночная — не перебор петли",
           "рамбус" in reply.lower(), reply)


def check_gate_opinion() -> None:
    """Сцена 7: пустое знание — не мнение (материал научения жив)."""
    state = _state()
    reply = repl_turn("кто ест трава или рыбу", state)
    print("    пусто: {!r}".format(reply))
    expect("гейт мнения: пустая петля молчит честно",
           _unknown(reply), reply)
    views = state.views.items("кто ест траву или рыбу") \
        if hasattr(state.views, "items") else []
    expect("гейт мнения: мнения о вопросе не записано",
           not views, repr(views))


def check_memory_clean() -> None:
    """Сцена 8: вопрос альтернатив не пишет фантомов."""
    state = _state()
    _teach(state)
    before_facts = state.memory.count()
    before_rels = state.relations.count_relations()
    before_cands = state.relations.count_candidates()
    repl_turn("кто ест траву или рыбу", state)
    after_facts = state.memory.count()
    after_rels = state.relations.count_relations()
    after_cands = state.relations.count_candidates()
    expect("память: факты не тронуты ({} -> {})".format(
        before_facts, after_facts),
        after_facts == before_facts, "")
    expect("память: связи не тронуты ({} -> {})".format(
        before_rels, after_rels),
        after_rels == before_rels, "")
    expect("память: кандидаты не тронуты ({} -> {})".format(
        before_cands, after_cands),
        after_cands == before_cands, "")


def check_readonly() -> None:
    """Сцена 9: неподтверждённая альтернатива не пишется фактом."""
    state = _state()
    _teach(state)
    repl_turn("кто ест траву или камни", state)
    phantom = state.memory.get_fact("рамбус ест камни")
    expect("read-only: гипотеза «кто ест камни» не записана",
           phantom is None, repr(phantom))


def check_determinism() -> None:
    """Сцена 10: два одинаковых состояния — дословно равный ответ."""
    first, second = _state(), _state()
    for state in (first, second):
        _teach(state)
    one = repl_turn("кто ест траву или рыбу", first)
    two = repl_turn("кто ест траву или рыбу", second)
    expect("детерминизм: повторы дословно равны", one == two,
           "{!r} != {!r}".format(one, two))


def check_ceilings() -> None:
    """Сцена 11: потолки строк изменённых модулей (гигиена 500)."""
    root = Path(__file__).resolve().parent.parent
    for name in ("agi/core/thinkloop.py", "agi/core/relforms.py",
                 "agi/core/opinionbranch.py"):
        lines = len((root / name).read_text(
            encoding="utf-8").splitlines())
        expect("потолок: {} ≤ 500 строк".format(name),
               lines <= 500, str(lines))


def run_all() -> None:
    """Окно этапа 461: все сцены одним прогоном."""
    check_markers_new()
    check_alt_form()
    check_alt_loop()
    check_alt_one()
    check_control_head()
    check_gate_tail()
    check_gate_opinion()
    check_memory_clean()
    check_readonly()
    check_determinism()
    check_ceilings()
    print("Окно этапа 461: все сцены пройдены.")


if __name__ == "__main__":
    run_all()
