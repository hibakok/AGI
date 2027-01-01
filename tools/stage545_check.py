# -*- coding: utf-8 -*-
"""Проверки этапа 545 — ДИАЛОГ КАК ДЕЙСТВИЕ: выбор ответа по исходам.

Доказывает (только ОЗУ, секунды):
1. без исходов порядок прежний — отрицательный контроль против необоснованной перестановки;
2. неудача понижает точную пару и способ, успех поднимает; опровергнутый единственный ответ молчит;
3. явная поправка штрафует показанный ответ и обучает альтернативу учителя;
4. ответ ума после молчания старого учителя судится по показанному голосу;
5. показанный учитель обучает совпавшего кандидата даже без голоса ума;
6. кандидаты не дублируются, реальные органы выбираются только после исходов;
7. политика переживает запись/чтение; повреждённые числа не читаются; без оборота нет обучения.

Запуск: python3 tools/stage545_check.py (из корня репозитория).
"""
from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agi.mind import choice, policy, text, voice  # noqa: E402
from agi.mind.mind import Mind  # noqa: E402
from agi.mind.policy import ANALOG, MEMORY, Policy  # noqa: E402

FAILED = []
FACTS = ["киты дышат лёгкими", "дельфины дышат лёгкими", "ворона это птица", "птицы откладывают яйца",
         "куры откладывают яйца", "стол это мебель"]
QUESTION = "ворона откладывает яйца?"


def check(name: str, ok: bool, detail: str = "") -> bool:
    """Одна проверка: печать и накопление провалов."""
    print("[ {} ] {}".format("OK " if ok else "FAIL", name) + (" — " + detail if detail else ""))
    if not ok:
        FAILED.append(name)
    return ok


def taught() -> Mind:
    """Ум с шестью фактами; исходов ответов ещё нет."""
    mind = Mind()
    for fact in FACTS:
        mind.hear(fact)
    return mind


def alternatives():
    """Два независимых кандидата для управляемой проверки политики."""
    return [("старый ответ", 0.99, "помню ответ", MEMORY),
            ("новый ответ", 0.8, "по аналогии с «кит»", ANALOG)]


def values() -> None:
    """1–2. Порядок без опыта и обучение на исходах."""
    model = Policy()
    options = alternatives()
    check("без исходов выбран прежний первый кандидат", model.choose(QUESTION, options) == options[0])
    model.note(QUESTION, "старый ответ", MEMORY, False)
    old, new = model.assess(QUESTION, options[0]), model.assess(QUESTION, options[1])
    check("неудача понижает показанный ответ ниже альтернативы", old < new and old < policy.MIN_VALUE,
          "{:.3f} < {:.3f}".format(old, new))
    check("после неудачи выбирается другая альтернатива", model.choose(QUESTION, options) == options[1])
    check("единственный опровергнутый ответ не повторяется", model.choose(QUESTION, options[:1]) is None)
    model.note(QUESTION, "новый ответ", ANALOG, True)
    check("успех закрепляет выбранную альтернативу", model.choose(QUESTION, options) == options[1])
    check("исход увеличивает меру политики", model.total == 2 and model.changed == 2)


def corrections() -> None:
    """3. Поправка обучает и штраф, и правильную альтернативу."""
    mind = taught()
    state = type("State", (), {"mind": mind})()
    options = alternatives()
    choice.remember(state, QUESTION, options, options[0], "новый ответ", True, False)
    good = choice.close(state, "нет, новый ответ", True)
    chosen = mind.policy.choose(QUESTION, options)
    check("поправка закрывает оборот неудачей", good is False)
    check("поправка обучает ответ учителя среди кандидатов", mind.policy.total == 2 and chosen == options[1])
    check("обученная политика пометила ум для записи", mind.dirty)


def shown_voice() -> None:
    """4–5. Фактически показанный голос и обучение без голоса ума."""
    mind = taught()
    state = type("State", (), {"mind": mind})()
    options = alternatives()
    choice.remember(state, QUESTION, options, options[0], "", True, False)
    check("ответ ума не судится молчанием заменённого учителя", choice.close(state, "расскажи ещё", False) is True)
    choice.remember(state, QUESTION, options, None, "новый ответ", False, False)
    check("показанный учитель закрывает оборот успехом", choice.close(state, "спасибо", False) is True)
    check("без голоса ума совпавший кандидат тоже учится", mind.policy.total == 2
          and mind.policy.sources[ANALOG] == [1, 1])


def live_path() -> None:
    """6. Настоящий голос, кандидаты и реакция через мост voice."""
    mind = taught()
    state = type("State", (), {"mind": mind, "mind_last": "", "mind_teacher": None})()
    voice.hear(QUESTION, state)   # живой оборот сначала слышит вопрос, затем отвечает
    shown = voice.first(QUESTION, "Не знаю.", "без ответа", state)
    check("живой мост сохранил кандидатов до реакции", state.mind_spoken and len(state.mind_choice.candidates) >= 1)
    voice.arrive("нет, это неверно", state, True)
    check("реакция дошла до политики через живой мост", mind.policy.total == 1)
    answer = mind.answer(QUESTION)[0]
    check("после явной поправки прежний ответ не повторяется", not answer.startswith("вероятно"), answer[:70])
    items = [item for item, _ in text.tokens(QUESTION)]
    options = mind.options(items)
    check("кандидаты уникальны по тексту", len({one[0] for one in options}) == len(options))
    bad = [one for one in options if one[0].startswith("вероятно")]
    check("опровергнутый орган не восстанавливает цену одной уверенностью",
          bool(bad) and mind.policy.assess(QUESTION, bad[0]) < policy.MIN_VALUE)


def storage() -> None:
    """7. Запись, чтение и отрицательный контроль повреждённых данных."""
    mind = taught()
    mind.policy.note(QUESTION, "старый ответ", MEMORY, False)
    folder = tempfile.mkdtemp(prefix="agi545_")
    mind.folder = folder
    mind.save()
    again = Mind(folder)
    check("ум с политикой читается с диска", again.load() and again.policy.total == 1)
    check("оценки способа и пары пережили чтение", again.policy.sources[MEMORY] == [0, 1]
          and len(again.policy.pairs) == 1)
    broken = Policy()
    broken.load_json({"total": -4, "sources": [["x", 3, 2]], "pairs": [["p", -1, 0]],
                      "choices": True, "changed": "1"})
    check("повреждённые числа не попадают в политику", broken.total == 0 and not broken.sources and not broken.pairs)
    state = type("State", (), {"mind": taught()})()
    check("без ожидающего оборота реакция ничего не учит", choice.close(state, "нет", True) is None
          and state.mind.policy.total == 0)


def run_all() -> None:
    """Все проверки этапа 545."""
    values()
    corrections()
    shown_voice()
    live_path()
    storage()
    print("итог: провалов {}".format(len(FAILED)))
    if FAILED:
        for name in FAILED:
            print("  - " + name)
        sys.exit(1)


if __name__ == "__main__":
    run_all()
