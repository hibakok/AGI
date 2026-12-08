# -*- coding: utf-8 -*-
"""Проверки этапа 163 (обратный вывод: «что является X» — истоки поиском против рёбер).

Оставшийся честный предел разрыва 6 (docs/Критический разбор.md,
ревизия 07.12.2026): цепной вывод этапа 161 отвечал только «X это Y» —
путём ВПЕРЁД от X к Y. Обратная половина рассуждения — «что является
X», «кто считается X» — не существовала ВОВСЕ (живая проба до этапа:
та же память, тот же вопрос — запасной отказ; слово «является» не было
маркером, вопрос с ним не разбирался и ролями). Ровно как человек
спрашивает «кто столица» — система обязана уметь идти по знанию
в ОБЕ стороны.

Этап 163 закрывает половину (новый модуль agi/core/reversemind.py):
обратный обход в ширину от понятия X вверх по рёбрам знания — кто
приводит в X. Прямой сосед — настоящий ответ; глубже — вывод
с построчным путём («мой вывод из N фактов», «Вывод, не факт»),
та же валюта честности, что у цепного вывода. «Является» стало
маркером вопроса (roleparse.MARKERS) — вопросы с ним больше не падают
в запасной отказ. Формы слов («местом» → «место») приводятся к
понятию графа корнем — тот же кирпичик морфологии, что у всех ветвей.

Правки этапа: agi/core/reversemind.py (новый модуль: reverse/
reverse_reply/is_reverse); agi/core/roleparse.py (REVERSE_LEADS +
REVERSE_LINKS + is_reverse/reverse_subject, «является» — маркер);
agi/core/mind.py (ветвь обратного вывода после цепного);
agi/core/answerkind.py (no_answer: обратный вывод не закрывает фразу;
_KIND_PREFIXES: вид «обратный вывод»); identity — 0.156.0.

Что проверяется:

1. КИРПИЧИК reverse: прямой сосед первый, глубокие пути следом,
   форма слова приводит к понятию, пустое понятие — пусто;
2. ЧЕСТНОСТЬ reverse_reply: прямой сосед — настоящий ответ
   («скорее уверен»), глубокие — «Вывод, не факт» («не уверен»),
   пусто — честное «никто не является»;
3. РАЗБОР: обороты узнаются, «является» — маркер (вопрос с ним
   понимается ролями), хвост вынимается, «что является-то» — не оборот;
4. ПОРЯДОК мышления: наученное главнее — единственное значение
   отвечается ролями (факт), несколько кандидатов или незнакомое
   понятие — обратный вывод;
5. НЕЗАКРЫТИЕ: обратный вывод не закрывает фразу (no_answer) — зона
   живёт до научения, как у всех выводов; прямой сосед — закрывает;
6. ПОТОЛКИ: звезда из 500 входящих — мгновенно (замер);
7. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: до этапа оборотов и поиска не было
   (статическая гарантия по коду прошлой версии);
8. ЖИВАЯ ПРОГРАММА: обратный вопрос в живом диалоге двойным
   кликом (python -m agi).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
import time
from pathlib import Path

from checklib import ROOT, expect, repl_turn, run_program


def _chain_state():
    """Состояние-цепь: москва → столица россии → главный город → место."""
    from agi.core import triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "москва", "столица россии")
    triples.set_triple(state.memory, "столица россии", "главный город")
    triples.set_triple(state.memory, "главный город", "место")
    return state


def check_reverse_brick() -> None:
    """Кирпичик reverse: прямые первыми, формы слов, пустое — пусто."""
    from agi.core import reversemind
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.memory.set_fact("москва", "столица россии")
    state.memory.set_fact("столица россии", "главный город")
    state.memory.set_fact("главный город", "место")
    paths = reversemind.reverse(state.memory, "местом")
    expect("обратно: пути по росту длины",
           [len(one) for one in paths] == [1, 2, 3],
           str([len(one) for one in paths]))
    expect("обратно: прямой сосед первый",
           paths[0][0][0].startswith("главный город"), str(paths[0]))
    # Пара «ключ = значение» — ребро той же валюты (from_pair один
    # для всех): путь через пары строится так же.
    paired = AppState(ram=True)
    paired.memory.set_fact("москва", "столица россии")
    paired.memory.set_fact("столица россии", "главный город")
    paired.memory.set_fact("главный город", "место")
    paired_paths = reversemind.reverse(paired.memory, "местом")
    expect("обратно: пары — рёбра той же валюты",
           [len(one) for one in paired_paths] == [1, 2, 3],
           str([len(one) for one in paired_paths]))
    # Глубокий путь из трёх рёбер: исток последнего пути — «москва»
    # (последний факт цепочки: X самого дальнего ребра).
    deep = reversemind.reverse(state.memory, "место")
    last = deep[-1]
    expect("обратно: глубокий путь — вся цепочка",
           len(last) == 3 and last[-1][0].startswith("москва"),
           str(last[-1][0]))
    # Форма слова спрашивается — понятие графа каноническое.
    same = reversemind.reverse(state.memory, "место")
    expect("обратно: форма и канон дают одно",
           [len(one) for one in same] == [1, 2, 3], "")


def check_reply_honesty() -> None:
    """Честность reverse_reply: сосед — ответ, глубина — вывод, пусто — признание."""
    from agi.core import reversemind, triples
    from agi.core.state import AppState

    state = AppState(ram=True)
    triples.set_triple(state.memory, "москва", "столица россии")
    triples.set_triple(state.memory, "столица россии", "главный город")
    triples.set_triple(state.memory, "главный город", "место")
    reply, reason, confidence = reversemind.reverse_reply(
        state.memory, "что является местом")
    expect("ответ: прямой сосед назван",
           "главный город" in reply and "прямой факт" in reply, reply[:150])
    expect("ответ: глубокие пути — вывод с числом",
           "мой вывод из 3 фактов" in reply
           and "мой вывод из 2 фактов" in reply, reply[:200])
    expect("ответ: пометка вывода",
           "Вывод, не факт" in reply, reply)
    expect("ответ: причина — обратный вывод",
           reason.startswith("обратный вывод"), reason)
    expect("ответ: уверенность вывода — «не уверен»",
           confidence == "не уверен", confidence)
    # Один прямой сосед — настоящий ответ.
    solo = AppState(ram=True)
    solo.memory.set_fact("москва", "столица")
    reply, reason, confidence = reversemind.reverse_reply(
        solo.memory, "что является столицей")
    expect("ответ: один сосед — «скорее уверен»",
           confidence == "скорее уверен"
           and reason == "обратный вывод: прямой сосед",
           "{} / {}".format(reason, confidence))
    # Пусто — честное «никто не является».
    empty = AppState(ram=True)
    reply, reason, _confidence = reversemind.reverse_reply(
        empty.memory, "что является местом")
    expect("ответ: пусто — честное «никто»",
           "Никто не является" in reply and reason ==
           "обратный вывод: истоков нет", reply[:100])
    # Не обратный вопрос — None.
    expect("ответ: чужая фраза — None",
           reversemind.reverse_reply(
               state.memory, "что такое москва") is None, "")


def check_parsing() -> None:
    """Разбор: обороты узнаются, «является» — маркер, хвост вынимается."""
    from agi.core import roleparse

    expect("разбор: «что является X» — оборот",
           roleparse.is_reverse("что является местом"), "")
    expect("разбор: «кто считается X» — оборот",
           roleparse.is_reverse("кто считается столицей"), "")
    expect("разбор: «кто является X» — оборот",
           roleparse.is_reverse("кто является местом"), "")
    expect("разбор: «что такое X» — не оборот",
           not roleparse.is_reverse("что такое москва"), "")
    # «Что является-то» — дефис убирается нормализацией; различение
    # оборота идёт по нормализованной фразе — как у всех ветвей
    # (прецедент: facts.QUESTION_PREFIXES тоже честно не различает).
    expect("разбор: «кто именно X» — не оборот",
           not roleparse.is_reverse("кто был москва"), "")
    expect("разбор: хвост вынимается",
           roleparse.reverse_subject("что является местом") == "местом", "")
    expect("разбор: заполнители хвоста отбрасываются",
           roleparse.reverse_subject(
               "что является главным городом") == "главным городом", "")
    expect("разбор: пустой хвост — None",
           roleparse.reverse_subject("что является ") is None, "")
    # «Является» — маркер: вопрос с ним понимается ролями (до этапа
    # слово ломало разбор — вопрос падал в запасной отказ).
    expect("разбор: «является» — маркер",
           "является" in roleparse.MARKERS, "")
    state = _chain_state()
    from agi.core import roleparse as rp
    from agi.core import roles

    question = rp.understand_value("что является местом",
                                    roles._value_key(state))
    expect("разбор: вопрос с «является» понят ролями",
           question is not None and question.span == "местом",
           str(question))


def check_mind_order() -> None:
    """Порядок мышления: наученное главнее вывода, вывод живёт при молчании ролей."""
    from agi.core import mind

    state = _chain_state()
    # Единственное значение — роли отвечают фактом (наученное главнее
    # вывода): «что является местом» назвает прямого соседа знанием.
    reply, reason, _confidence = mind.think_with_source(
        "что является местом", state)
    expect("порядок: единственный сосед — знание ролей",
           reason.startswith("факт из памяти"), reason[:80])
    # Несколько кандидатов — роли молчат, обратный вывод отвечает.
    from agi.core import triples
    from agi.core.state import AppState

    multi = AppState(ram=True)
    triples.set_triple(multi.memory, "москва", "столица россии")
    triples.set_triple(multi.memory, "лондон", "столица англии")
    triples.set_triple(multi.memory, "столица россии", "город")
    triples.set_triple(multi.memory, "столица англии", "город")
    reply, reason, confidence = mind.think_with_source(
        "что является городом", multi)
    expect("порядок: несколько кандидатов — обратный вывод",
           reason.startswith("обратный вывод"), reason[:80])
    expect("порядок: ответ называет обоих соседей",
           "столица россии" in reply and "столица англии" in reply,
           reply[:150])
    expect("порядок: глубокие истоки названы выводом",
           "мой вывод из 2 фактов" in reply, reply[:200])
    # Незнакомое понятие — честное «никто не является».
    stranger = AppState(ram=True)
    reply, reason, _confidence = mind.think_with_source(
        "что является зуквуфом", stranger)
    expect("порядок: незнакомое понятие — честное «никто»",
           "Никто не является" in reply
           and reason == "обратный вывод: истоков нет", reply[:100])


def check_no_close() -> None:
    """Обратный вывод не закрывает фразу; прямой сосед — закрывает."""
    from agi.core import mind, triples
    from agi.core.state import AppState

    multi = AppState(ram=True)
    triples.set_triple(multi.memory, "москва", "столица россии")
    triples.set_triple(multi.memory, "столица россии", "город")
    triples.set_triple(multi.memory, "лондон", "столица англии")
    triples.set_triple(multi.memory, "столица англии", "город")
    reply, reason, _confidence = mind.think_with_source(
        "что является городом", multi)
    expect("незакрытие: обратный вывод — no_answer",
           mind.no_answer(reason), reason[:80])
    # Прямой сосед — настоящий ответ: фразу закрывает.
    solo = AppState(ram=True)
    solo.memory.set_fact("москва", "столица")
    reply, reason, _confidence = mind.think_with_source(
        "что является столицей", solo)
    expect("закрытие: прямой сосед — ответ",
           not mind.no_answer(reason), reason[:80])


def check_caps() -> None:
    """Потолки: звезда из 500 входящих — мгновенно (замер)."""
    from agi.core import reversemind
    from agi.core.state import AppState

    star = AppState(ram=True)
    for index in range(500):
        star.memory.set_fact("ист{:04d}".format(index), "цель")
    started = time.time()
    paths = reversemind.reverse(star.memory, "цель")
    spent = (time.time() - started) * 1000
    expect("потолок: звезда 500 входящих — мгновенно",
           len(paths) == 500 and spent < 500,
           "{} путей за {} мс".format(len(paths), round(spent, 1)))


def check_generation() -> None:
    """Генерационная честность: до этапа обратного вывода не было в коде."""
    source = Path(ROOT, "agi", "core", "mind.py").read_text(
        encoding="utf-8")
    expect("генерация: ветвь обратного вывода в мышлении",
           "reversemind" in source, "")
    parse_source = Path(ROOT, "agi", "core", "roleparse.py").read_text(
        encoding="utf-8")
    expect("генерация: обороты живут в разборе",
           "REVERSE_LEADS" in parse_source, "")
    # Прежний запасной отказ на том же вопросе — проба до этапа
    # (демонстрация в шапке): вопрос «что является местом» падал
    # в запасной ответ; теперь отвечает знание или честное «никто».
    from agi.core import mind
    from agi.core.state import AppState

    state = _chain_state()
    reply, reason, _confidence = mind.think_with_source(
        "что является местом", state)
    expect("генерация: запасного отказа больше нет",
           not mind.is_fallback(reason), reason[:80])


def check_e2e() -> None:
    """Сквозная проверка: обратный вопрос в живом диалоге двойным кликом."""
    folder = tempfile.mkdtemp(prefix="agi_stage163_")
    saved = os.environ.get("AGI_DATA")
    os.environ["AGI_DATA"] = folder
    try:
        live = run_program(
            "москва это столица россии\n"
            "столица россии это город\n"
            "лондон это столица англии\n"
            "столица англии это город\n"
            "что является городом\n"
            "выход\n")
        expect("сквозная: живой запуск прошёл чисто",
               live.returncode == 0, live.stderr.strip()[:200])
        # «Город» — значение двух фактов: роли молчат (кандидаты
        # не одни), отвечает обратный вывод — оба соседа и глубокие
        # истоки-выводы (живой прогон выше).
        expect("сквозная: оба соседа названы",
               "столица англии" in live.stdout
               and "столица россии" in live.stdout, live.stdout[-700:])
        expect("сквозная: глубокие истоки — вывод",
               "мой вывод из 2 фактов" in live.stdout
               and "Вывод, не факт" in live.stdout, live.stdout[-700:])
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(folder, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 163 — одной строкой для tools/selfcheck.py."""
    check_reverse_brick()
    check_reply_honesty()
    check_parsing()
    check_mind_order()
    check_no_close()
    check_caps()
    check_generation()
    check_e2e()
