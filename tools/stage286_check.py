# -*- coding: utf-8 -*-
"""Проверки этапа 286: вопросный ключ корнем и покорневая сверка.

Этап родила живая проба ДО кода (tools/probe286_before.py, заморожена
той же сессией; остаток № 1 ревизии 84): вопрос о поглощённом
предмете в другой форме падежа («что ты знаешь о мурене» при живой
«отв:мурену») оставался без вопросного ключа (слово «мурене»
в «отв:»-пространстве точным словом не живёт), первая встреча
формы платила ветвью, а дословная сверка РАСЩЕПЛЯЛА предмет
на цепи по падежам («отв:мурену» и «отв:мурене» — одна и та же
мурена).

Закрыто этапом 286 (0.277.0), шаг 3а столпа «Поглощение без
заминок» (уровень 10): (1) НОВЫЙ модуль agi/core/embedstem.py —
вопросный ключ разрешается КОРНЕМ (mark_ask — одно место правды
для ask-времени ownmodel.asked и write-времени ownmodel.done,
ранг — встречи вопросных индексов, детерминизм — алфавит);
(2) покорневая сверка двойника (twinwalk.rooted — «мурену»
и «мурене» одна корзина «мурен», прецедент спряжения этапа 269):
мера (compare) и ворота поглощения (taken) говорят одним языком
корней, звучат ТОЧНЫЕ слова прохода.

Что проверяется:

1. КЛЮЧ КОРНЕМ ЖИВ: поглощённая мурена + вопрос «о мурене» ->
   ask_words() = [«отв:мурену»] (разрешение корнем, не точное
   слово); «об осётре» -> [«отв:осётра»] (одушевлённый падеж).
2. ПОГЛОЩЕНИЕ ФОРМЫ С ПЕРВОЙ ВСТРЕЧИ: о-мурене — ПЕРВАЯ встреча
   отвечает порождением (прежде — ветвь платила встречу).
3. РАСЩЕПЛЕНИЯ НЕТ: «отв:мурене» НЕ заводится вовсе (взятие
   работы до ветви — эхо шапки не звучит, цепи по падежам нет).
4. СВОЯ ФОРМА ЗВУЧИТ: поглощённый ответ несёт «мурену» и НЕ
   несёт «мурене» — порождение говорит своей формой предмета.
5. ПРЕЖНЯЯ ФОРМА ЦЕЛА: «про мурену» после о-формы поглощена.
6. КОРЕНЬ НЕ ВЫДУМАН: девственный предмет («жирафа») — ключа
   нет (корзина пуста), первая встреча отвечает ВЕТВЬЮ.
7. РАНГ ВОПРОСНЫМИ ВСТРЕЧАМИ: resolve выбирает слово корзины
   С вопросными данными (мурену с индексами, не мурена без).
8. ТОЧНОЕ СЛОВО ГЛАВНЕЕ КОРНЯ: knows жив — ключ точный.
9. ПОКОРНЕВАЯ СВЕРКА: rooted — формы одного слова равны, чужие
   корни не равны; compare меряет тем же языком.
10. ДЕТЕРМИНИЗМ: одинаковый опыт — одинаковый ключ и склад.

Запуск: python tools/stage286_check.py (или из selfcheck).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from checklib import expect, repl_learn  # noqa: E402


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _absorbed():
    """Живое состояние: мурена выучена и ПОГЛОЩЕНА (12 встреч)."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for _ in range(12):
        repl_learn("что ты знаешь про мурену", state)
    return state


def _clash():
    """Живое состояние столкновения: мурена поглощена, осётр тоже."""
    state = _absorbed()
    repl_learn("осётр — это рыба", state)
    repl_learn("осётр живёт в реке", state)
    for _ in range(12):
        repl_learn("что ты знаешь про осётра", state)
    return state


def check_key_by_root() -> None:
    """1: ключ корнем жив для обоих падежей."""
    from agi.core import ownmodel

    state = _clash()
    mark = ownmodel.OwnModel.MARK
    state.embed.own.asked("что ты знаешь о мурене")
    expect("286-ключ: «мурене» разрешается корнем в «отв:мурену»",
           state.embed.own.ask_words() == [mark + "мурену"],
           str(state.embed.own.ask_words()))
    state.embed.own.asked("что ты знаешь об осётре")
    expect("286-ключ: «осётре» разрешается корнем в «отв:осётра»",
           state.embed.own.ask_words() == [mark + "осётра"],
           str(state.embed.own.ask_words()))


def check_form_absorbed_first_meeting() -> None:
    """2: падежная форма поглощается С ПЕРВОЙ встречи."""
    state = _absorbed()
    reply, reason, _ = repl_learn("что ты знаешь о мурене", state)
    # ЭТАП 290 (намеренное обновление контракта, прецедент 263->264;
    # ПОТОЧНОСТЬ ПОГЛОЩЕНИЯ): сводка ЦЕЛИКОМ — с хвостом факта.
    # ЭТАП 296 (ЗНАК ПО КОРНЮ, намеренное обновление контракта):
    # о-форма несёт знаки ветви (карточка при «мурене» вешает «:»
    # на «мурену» прохода — язык сверки знака совпал с языком
    # сверки прохода, этап 286; прежде знак чужой формы молчал
    # и о-форма звучала сухо).
    expect("286-форма: ПЕРВАЯ встреча — порождение ЦЕЛИКОМ",
           reason.startswith("поглощение порождением")
           and reply == "всё, знаю мурену:\nфакты форме слова:\n"
                       "мурену— похоже форму слова мурена, которое знаю:\n"
                       "сказали разговоре: мурена— рыба.",
           "{}/{}".format(reply[:44], reason[:44]))


def check_no_case_fork() -> None:
    """3: расщепления предмета по падежам нет."""
    from agi.core import ownmodel

    state = _absorbed()
    repl_learn("что ты знаешь о мурене", state)
    mark = ownmodel.OwnModel.MARK
    expect("286-расщепление: «отв:мурене» не заводится вовсе",
           mark + "мурене" not in state.embed._vocab,
           str([word for word in state.embed._vocab
                if "мурен" in word]))


def check_own_form_sounds() -> None:
    """4: порождение говорит своей формой предмета."""
    state = _absorbed()
    reply, _, _ = repl_learn("что ты знаешь о мурене", state)
    words = reply.split()
    # ЭТАП 296: знак честно клеится к своему слову («мурену—»),
    # чистая валюта слов — без знаков (re.sub «мурену» из «мурену—»).
    import re

    clean = [re.sub(r"[^\w]", "", word) for word in words]
    expect("286-форма: ответ несёт «мурену» и не несёт «мурене»",
           "мурену" in clean and "мурене" not in clean,
           reply[:60])


def check_old_form_intact() -> None:
    """5: прежняя форма («про мурену») поглощена после о-формы."""
    state = _absorbed()
    repl_learn("что ты знаешь о мурене", state)
    reply, reason, _ = repl_learn("что ты знаешь про мурену", state)
    expect("286-прежняя форма: «про мурену» отвечает порождением",
           reason.startswith("поглощение порождением")
           and reply == "всё, знаю мурену:\nфакты форме слова:\n"
                       "мурену— похоже форму слова мурена, которое знаю:\n"
                       "сказали разговоре: мурена— рыба.",
           "{}/{}".format(reply[:44], reason[:44]))


def check_virgin_no_fabrication() -> None:
    """6: девственный предмет — корень не выдумывает ключ."""
    from agi.core import ownmodel

    state = _absorbed()
    state.embed.own.asked("что ты знаешь о жирафе")
    expect("286-девственный: корзина пуста — ключ молчит",
           state.embed.own.ask_words() == [],
           str(state.embed.own.ask_words()))
    reply, reason, _ = repl_learn("что ты знаешь о жирафе", state)
    expect("286-девственный: первая встреча — ВЕТВЬ отвечает",
           not reason.startswith("поглощение порождением")
           and reason.startswith("сводка"),
           "{}/{}".format(reply[:40], reason[:40]))


def check_rank_by_ask_meets() -> None:
    """7: ранг разрешения — вопросные встречи корзины."""
    from agi.core import embedstem, ownmodel

    state = _absorbed()
    mark = ownmodel.OwnModel.MARK
    found = embedstem.resolve(state.embed, "мурене")
    expect("286-ранг: корзину ведёт слово с вопросными данными",
           found == mark + "мурену",
           str(found))


def check_exact_word_first() -> None:
    """8: точное слово главнее корня."""
    from agi.core import embedstem, ownmodel

    state = _absorbed()
    mark = ownmodel.OwnModel.MARK
    state.embed.own.asked("что ты знаешь про мурену")
    expect("286-точное: knows жив — ключ точный, без разрешения",
           state.embed.own.ask_words() == [mark + "мурену"]
           and embedstem.mark_ask(state.embed, []) == [],
           str(state.embed.own.ask_words()))


def check_rooted_compare() -> None:
    """9: покорневая сверка — формы равны, чужие корни нет."""
    from agi.core import twinwalk

    expect("286-rooted: формы одного слова равны",
           twinwalk.rooted(["мурену"], ["мурене"]) is True,
           "мурену/мурене")
    expect("286-rooted: чужие корни не равны",
           twinwalk.rooted(["мурену"], ["осётра"]) is False,
           "мурену/осётра")
    expect("286-rooted: точное равенство живо",
           twinwalk.rooted(["мурену", "факты"], ["мурену", "факты"])
           is True,
           "точное")


def check_determinism() -> None:
    """10: одинаковый опыт — одинаковый ключ и склад."""
    from agi.core import ownmodel

    first = _absorbed()
    second = _absorbed()
    mark = ownmodel.OwnModel.MARK
    first.embed.own.asked("что ты знаешь о мурене")
    second.embed.own.asked("что ты знаешь о мурене")
    expect("286-детерминизм: одинаковый опыт — одинаковый ключ",
           first.embed.own.ask_words() == second.embed.own.ask_words()
           == [mark + "мурену"],
           "{}/{}".format(first.embed.own.ask_words(),
                          second.embed.own.ask_words()))
    expect("286-детерминизм: одинаковый склад",
           first.twin.rows() == second.twin.rows(),
           "{}/{}".format(first.twin.rows(), second.twin.rows()))


def run_all() -> None:
    """Все проверки этапа 286 (порядок — как в докстринге)."""
    check_key_by_root()
    check_form_absorbed_first_meeting()
    check_no_case_fork()
    check_own_form_sounds()
    check_old_form_intact()
    check_virgin_no_fabrication()
    check_rank_by_ask_meets()
    check_exact_word_first()
    check_rooted_compare()
    check_determinism()


if __name__ == "__main__":
    run_all()
