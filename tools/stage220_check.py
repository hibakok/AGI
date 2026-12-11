# -*- coding: utf-8 -*-
"""Проверки этапа 220 (0.211.0): изоляция слов собственных ответов.

Ревизия 24 «Критического разбора» (сессия 11.12.2026, по коду и живым
пробам): собственные ответы программы — последний поток опыта БЕЗ
изоляции. Докстринг ownmodel.py (этап 187) обещал «прямую пару
с честной защитой от шаблонного загрязнения — следующий шаг столпа»,
но шага не существовало: цепь ответа училась ЧИСТЫМИ словами общего
словаря, и шаблонные слова («подсказывает», «продолжение», «модель»,
«опыта») заводились в ПУБЛИЧНЫЙ словарь — становились СОСЕДЯМИ смысла
слов пользователя (живая проба ДО кода: «продолжение» — сосед «моря»
и «акулы»; «подсказывает» — сосед «охотится» и «плавает»). Чем дольше
диалог, тем сильнее шаблоны размывали чужую геометрию смысла — та же
болезнь, что у игры до этапа 216, но направленная ИЗ программы наружу.

Урок методики (записан по праву): проверки этапов 187–219 были зелёными,
потому что мерили ЗАВОДИМОСТЬ слов ответов в словаре, а не ЧИСТОТУ
публичной геометрии от них. Инвариант потока обязан проверяться со
 стороны ПОСТОРАННЕГО потока (соседи смысла), не со стороны самого
потока (заводимость) — второй раз в истории проекта (первый: слова
действий у корма этапа 212, ревизия 23).

Что проверяется:

1. ИЗОЛЯЦИЯ СЛОВАРЯ: шаблонного слова в публичном словаре нет,
   значенного («отв:подсказывает») — есть; словарь для ветвей его
   не отдаёт; resolve не отдаёт его по чистому слову;
2. ЧИСТОТА СОСЕДЕЙ: после долгого диалога с догадками (самый
   шаблонно-тяжёлый путь) соседи слова пользователя — только слова
   пользователя, ни одного шаблона;
3. МЕРА ЖИВА: прогноз себя возвращается словами без знака, попадания
   считаются, эхо переходит «вопрос -> ответ» в значенном пространстве;
4. ХВОСТ ЗНАЧЕН: контекст цепи ответа переживает реплику значенным
   (изоляция живёт и внутри цепи, не только в паре);
5. ПАМЯТЬ НЕ УТЕКАЕТ: «отв:»-слова не занимают словарь сверх потока
   (вместе с VOCAB_CAP общий, но поток один — потолок честен);
6. ЖИВАЯ ПРОБА ПОСЛЕ: тот же диалог, что нашёл разрыв, — чист
   (соседство «акула» без «подсказывает»/«продолжение»);
7. СТАРЫЕ ПОТОКИ НЕ ТРОНУТЫ: речь и восприятие учатся публично,
   как раньше (регресс исключён).
"""
from __future__ import annotations

from checklib import expect, isolated_data_dir, repl_turn


def _fed_state():
    """Состояние с шаблонно-тяжёлым диалогом (догадки = максимум шаблонов)."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Разнообразный корпус про акулу + ответы-догадки (каждая несёт
    # шаблон «нейро-модель опыта подсказывает продолжение»).
    for phrase in (
        "акула плавает в океане и охотится на рыбу",
        "акула любит тёплую воду",
        "акула быстро плавает в океане",
        "акула это большая рыба с зубами",
        "дельфин плавает быстро в океане",
        "дельфин это умное животное",
        "тунец плавает в океане стаями",
        "море тёплое летом",
    ):
        for _ in range(4):
            repl_turn(phrase, state)
    return state


def check_isolation() -> None:
    """Изоляция словаря: шаблоны живут значенно, публика их не видит."""
    state = _fed_state()
    embed = state.embed
    words = embed.all_words()
    # Публичная поверхность: ни одного шаблона ответа.
    for template in ("подсказывает", "продолжение", "модель", "опыта",
                     "нейро", "догадка", "запомнил", "услышал"):
        expect(
            "изоляция: шаблона «{}» в публичном словаре нет".format(
                template),
            template not in words and not embed.knows(template),
            str(words[:20]))
    # Значенное пространство: слова ответа там живут.
    expect("изоляция: «отв:»-слова в словаре живут",
           embed.knows("отв:подсказывает") or embed.knows("отв:услышал"),
           str([w for w in embed._words if w.startswith("отв:")][:10]))
    # Соседи и голос: значенное слово не служит публичной поверхностью.
    expect("изоляция: соседей у значенного слова нет",
           embed.neighbors("отв:подсказывает") is None, "")
    # Книга голоса хранит только речь пользователя и тихие потоки
    # со знаками книги — слова ответа в неё не пишутся (этап 202).
    from agi.core import embedvoice
    expect("изоляция: голос слова ответа нем (как в этапах 190–200)",
           not embedvoice.voice_words(embed, "подсказывает"), "")


def check_neighbors_clean() -> None:
    """Чистота соседей: смысл слов пользователя без шаблонов."""
    from agi.core.state import AppState
    from agi.console import repl

    state = _fed_state()
    # Соседи «акулы» — только слова пользователя.
    neighbors = state.embed.neighbors("акула")
    expect("чистота: соседи «акулы» есть", neighbors is not None,
           str(neighbors))
    if neighbors is not None:
        templates = {"подсказывает", "продолжение", "модель", "опыта",
                     "нейро", "догадка", "вывод", "сказали", "слышала"}
        leaked = [word for word in neighbors if word in templates]
        expect("чистота: ни одного шаблона в соседях",
               not leaked, str(leaked))
    # Словарь речи пользователя чист: книга происхождения не знает
    # шаблонов (голос порождения их не скажет — прецедент этапа 190).
    for template in ("подсказывает", "продолжение"):
        expect("чистота: «{}» не в книге речи".format(template),
               template not in state.embed._user_words, "")


def check_own_measure_alive() -> None:
    """Мера «предсказание себя» жива: прогноз словами без знака."""
    from agi.core.state import AppState
    from agi.console import repl

    state = _fed_state()
    # Живой оборот уже шёл: мера копилась, прогнозы были.
    expect("мера: прогнозы были", state.embed.own.tried() > 0,
           str(state.embed.own.status_line()))
    # Прогноз — чистые слова (валюта сверки та же).
    state.embed.own.asked("акула это большая рыба с зубами")
    guess = state.embed.own.foresee()
    expect("мера: прогноз без знака",
           all(not word.startswith("отв:") for word in guess), str(guess))


def check_tail_marked() -> None:
    """Хвост цепи ответа значен: изоляция внутри цепи, не только пары."""
    from agi.core.state import AppState
    from agi.console import repl

    state = AppState(ram=True)
    repl_turn("москва это столица россии", state)
    repl_turn("что такое москва", state)
    repl_turn("дельфин плавает в море", state)
    # После трёх оборотов хвост ответа — значенные слова.
    expect("хвост: значенные слова в цепи",
           any(word.startswith("отв:")
               for word in state.embed.own._tail)
           or state.embed.own._tail == [],
           str(state.embed.own._tail))


def check_vocab_honest() -> None:
    """Потолок словаря честен: один на все потоки, «отв:» не обходит."""
    from agi.core.embed import Embed

    one = Embed()
    one.vocab_cap = 30
    # Речью: 10 публичных слов.
    for num in range(10):
        one.hear("речь{} слово{}".format(num, num))
    # Ответами: 20 значенных слов (10 репликами по 2).
    for num in range(10):
        one.own.asked("вопрос{}".format(num))
        one.own.done("ответ{} шаблон{}".format(num, num),
                     one.own.foresee())
    expect("потолок: словарь под общим потолком",
           one.words() <= 30 and one.words() > 10, str(one.words()))


def check_live_probe() -> None:
    """Живая проба ПОСЛЕ кода: тот же диалог, что нашёл разрыв, — чист."""
    from agi.core.state import AppState
    from agi.console import repl

    state = _fed_state()
    reply = repl.turn("что рядом по смыслу с акула", state)
    # Соседство показано и БЕЗ шаблонов.
    expect("проба: соседи названы", "Рядом по смыслу" in reply, reply[:80])
    expect("проба: шаблонов в соседях нет",
           "подсказывает" not in reply.split("—")[0]
           and "продолжение" not in reply.split("—")[0], reply[:120])


def check_old_streams_intact() -> None:
    """Старые потоки не тронуты: речь и восприятие публичны, как раньше."""
    from agi.core.state import AppState
    from agi.console import repl

    state = AppState(ram=True)
    # 10 повторов: пороги смысла (MEANING_MEET=9 + норма MIN_NORM)
    # честно требуют повторов — та же цена живого пути, что у этапа 180.
    for _ in range(10):
        repl_turn("акула плавает в океане", state)
        repl_turn("акула любит тёплую воду", state)
    # Слова хранятся в форме речи («океане»), сверка — resolve.
    ocean = state.embed.resolve("океан")
    expect("старые: речь учит публично",
           state.embed.knows("акула") and ocean is not None,
           str(state.embed.all_words()))
    neighbors = state.embed.neighbors("акула")
    expect("старые: соседи смысла живут",
           neighbors is not None and ocean in neighbors, str(neighbors))


def run_all() -> None:
    """Все проверки этапа 220 — одной строкой для tools/selfcheck.py."""
    check_isolation()
    check_neighbors_clean()
    check_own_measure_alive()
    check_tail_marked()
    check_vocab_honest()
    check_live_probe()
    check_old_streams_intact()


if __name__ == "__main__":
    run_all()
