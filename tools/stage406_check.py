# -*- coding: utf-8 -*-
"""Проверки этапа 406: ПРОСЬБА СУЩЕСТВИТЕЛЬНЫМ — ВРАТА УЧЁБЫ СЛЫШАТ
БЕЗ ГЛАГОЛА (инварианты врат после ослабления).

Сцены (по пробе tools/probe406_before.py, замер ДО кода):

- А. ВРАТА: просьбы с головой-существительным доходят до синтеза
  и звучат; parse возвращает предмет без искажения;
- Б. КОНТРОЛЬ ЧЕСТНОСТИ: повествования с тем же видом НЕ становятся
  просьбами (спрягаемый глагол, вопросное слово, «или», живая
  голова); определения («москва — столица») живут прежним путём;
- В. ОДНА ПАРА: голова-существительное с одной парой — честное
  «мало примеров» (synteach, врата одни на обе двери);
- Г. ПРЕЖНИЙ ПУТЬ ПОбИТОВО: повелительные головы проходят как
  раньше (CANT_DOERS, морфология, «ты»-форма), золотые фразы
  синтеза не изменились.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import checklib  # noqa: E402

from agi.core import mind, synparse  # noqa: E402
from agi.core.state import AppState  # noqa: E402


def expect(title: str, ok: bool, detail: str = "") -> None:
    """Одна проверка с честным итогом (как у всех проверок этапов)."""
    checklib.expect(title, ok, detail)


def says(answer: str) -> bool:
    """Ответ — состоявшаяся способность."""
    return "НАШЛА" in answer or "уже есть" in answer


NOUN_HEADS = [
    "первые буквы слов: мама мыла раму = ммр, кот ел рыбу = кер",
    "заглавные буквы: мир = МИР, дом = ДОМ",
    "количество согласных: молоко = 3, вода = 3",
    "средняя длина слов: дом кот = 3, а бб = 2",
    "первая буква каждого слова: дом кот = д к, лес сом = л с",
]


def gates() -> None:
    """А: просьбы с головой-существительным доходят и звучат."""
    for phrase in NOUN_HEADS:
        parsed = synparse.parse(phrase)
        expect("406-А: parse принял «{}»".format(
                   phrase.split(":")[0][:28]),
               parsed is not None,
               "предмет" if parsed else "None")
        answer = mind.think(phrase, AppState(ram=True))
        expect("406-А: звучит «{}»".format(phrase.split(":")[0][:28]),
               says(answer), answer[:60])


def honesty() -> None:
    """Б: повествования того же вида — НЕ просьбы.

    Сессия 207 (ЭТАП 410, врата вопросной головы): две фразы
    этой сцены («сколько раз встречается…», «чётное или
    нечётное…» с парами) — граница ЭПОХИ 406, снятая сознательно:
    материал пар «вход = ответ» — самая сильная печать учёбы,
    и вопросная голова с парами УЧИТ (врата — synrequest.py,
    проверки — stage410_check). Здесь остаются честные контроли
    406, живущие ВСЕГДА: повествование со спрягаемым глаголом
    («живёт: кот = дома») и вопрос БЕЗ пар («сколько раз
    встречается буква о в слове молоко?» — спрашивание, спрос
    cantdo).
    """
    not_requests = [
        "живёт: кот = дома, пёс = во дворе",       # спрягаемый глагол
        "сколько раз встречается буква о в слове молоко?",  # вопрос без пар
        "чётное или нечётное число букв: дом?",    # вопрос без пар
    ]
    for phrase in not_requests:
        expect("406-Б: не просьба «{}»".format(phrase[:32]),
               synparse.parse(phrase) is None,
               "None — ворота честны")
    # Определение без «=» живёт прежним путём (stated):
    defined = mind.think("москва — столица россии", AppState(ram=True))
    expect("406-Б: определение живёт прежним путём",
           "запомнил" in defined or "Услышал" in defined, defined[:60])


def one_pair() -> None:
    """В: одна пара с головой-существительным — «мало примеров»."""
    answer = mind.think("первые буквы слов: мама мыла раму = ммр",
                        AppState(ram=True))
    expect("406-В: одна пара — честное «мало примеров»",
           "мало примеров" in answer or "пример" in answer
           and "НАШЛА" not in answer, answer[:80])


def old_path() -> None:
    """Г: прежний путь повелительных голов — побитово."""
    state = AppState(ram=True)
    found = mind.think(
        "посчитай буквы: дом кот = 7, море сон = 8", state)
    expect("406-Г: повелительная голова (CANT_DOERS) прежняя",
           says(found) and "длина" in found, found[:60])
    morphed = mind.think(
        "сдвинь буквы по алфавиту: абв = бвг, дом = епн",
        AppState(ram=True))
    expect("406-Г: повелительная морфология прежняя",
           says(morphed), morphed[:60])
    plural = mind.think(
        "посчитайте буквы: дом кот = 7, море сон = 8",
        AppState(ram=True))
    expect("406-Г: «ты»-форма множественного числа прежняя",
           "посчитай буквы" in plural and says(plural), plural[:60])


def run_all() -> None:
    """Все проверки этапа одной функцией (протокол stages.py)."""
    gates()
    honesty()
    one_pair()
    old_path()


if __name__ == "__main__":
    os.environ.setdefault("AGI_DATA", checklib.isolated_data_dir())
    run_all()
