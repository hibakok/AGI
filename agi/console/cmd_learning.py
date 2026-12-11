"""Команды обучения (группа «Обучение»): научи / уроки / разучи / чему / неправда.

Вынесены из console/commands.py по прецеденту cmd_memory.py (файл
упёрся в лимит 500 строк — заметка этапа 51 в Наработках): реестр
COMMANDS остаётся тонким, обработчики живут по темам рядом с cmd_memory.
Функции и поведение те же; новое место — чтобы реестр продолжал
расти, не упираясь в потолок.
"""
from __future__ import annotations

from typing import Optional

from ..core import answerkind
from ..core.state import AppState
from . import learn, remind  # remind — закрытие зон (гигиена этапа 99)


def cmd_learn_what(args: str, state: AppState) -> Optional[str]:
    """чему научиться [N | слова | N = ответ]: карта слепых зон.

    Этап 11 docs/ROADMAP.md. Без аргументов — список зон с подсказками
    («чему научиться»). «чему научиться N» — раскрыть зону номер N:
    фраза + частичное знание по её словам (этап 13: знакомые слова
    с фактами и незнакомые — учить не вслепую) + готовое правило из
    слов зоны (этап 14) + способ закрытия. «чему научиться N = ответ» —
    закрыть зону N уроком сразу из списка. «чему научиться <слова>» —
    фильтр: только зоны, содержащие все эти слова (этап 14 — зоны
    под рукой, кирпичик learn.zones_word).

    Этап 65: канонический вызов — «чему» и «чему научиться …»; «чему
    равно два» — вопрос о мире: None, фраза уходит мышлению (прежде
    команда перехватывала любой вопрос на «чему», показывая фильтр
    зон вместо ответа).
    """
    rest = args.strip()
    # Отбрасываем слово «научиться» (приглашение «чему научиться 1 …»).
    if rest.lower().startswith("научиться"):
        rest = rest[len("научиться"):].strip()
    elif rest:
        return None  # вопрос не о зонах — пусть думает мышление
    if not rest:
        return learn.gaps_report(state)
    # Номер зоны — первое слово, если это число: «1 = ответ», «1».
    first = rest.split()[0]
    if not first.isdigit():
        return learn.zones_word(state, rest)
    number = int(first)
    found, phrase = learn.gap_by_number(state, number)
    if not found:
        return "Зоны с номером {} нет (посмотрите «чему научиться»).".format(number)
    if "=" not in rest:
        return learn.gap_details(state, number, phrase)
    _, _, reply = rest.partition("=")
    return learn.close_gap(state, phrase, reply)


def cmd_teach(args: str, state: AppState) -> str:
    """научи фраза = ответ: привязать ответ к фразе (простое обучение)."""
    if "=" not in args:
        return "Формат: научи фраза = ответ"
    phrase, _, reply = args.partition("=")
    if not state.lessons.teach(phrase, reply):
        return "Фраза и ответ не должны быть пустыми."
    # Урок закрывает слепую зону, если фраза была в списке без ответа:
    # теперь на неё есть ответ — зона решена (этап 11). Закрытие идёт
    # через общий кирпичик learn.close_zone, чтобы прогресс встречи
    # считался одинаково у всех способов закрытия (этап 14).
    learn.close_zone(state, phrase)
    # Этап 138 (петля R19 — третья правка): урок — знание БЕЗ факта,
    # версия памяти его не видит, а зоны-формы фразы («покажи интересные
    # истории» против урока «покажи интересную историю») закрываются
    # ближайшим закрытием: слова фразы копятся в свежести, и ближайшее
    # закрытие тронет зоны с ними — как трогал полный прогон.
    for word in phrase.split():
        state.fresh.learn(word)
    return "Выучил: «{}» -> «{}».".format(" ".join(phrase.split()), " ".join(reply.split()))


def cmd_lessons(args: str, state: AppState) -> str:
    """уроки: список всех выученных фраз и ответов."""
    if state.lessons.count() == 0:
        return "Уроков нет: меня ещё ничему не учили."
    lines = ["Выученные уроки ({}):".format(state.lessons.count())]
    lines += ["— {} -> {}".format(phrase, reply) for phrase, reply in state.lessons.items()]
    return "\n".join(lines)


def cmd_unlearn(args: str, state: AppState) -> str:
    """разучи фразу: удалить урок."""
    phrase = args.strip()
    if not phrase:
        return "Формат: разучи фраза"
    if state.lessons.forget(phrase):
        return "Урок «{}» забыт.".format(phrase)
    return "Урока «{}» не было.".format(phrase)


def cmd_synonym(args: str, state: AppState) -> str:
    """синоним слово = слово: считать два слова синонимами (в обе стороны)."""
    if "=" not in args:
        return ("Формат: синоним слово = другое слово "
                "(пишите слова в той форме, в какой спрашиваете)")
    one, _, other = args.partition("=")
    if not state.synonyms.add(one, other):
        return "Оба слова не должны быть пустыми (и это не одно слово дважды)."
    # Пара синонимов закрывает зоны, фразы которых теперь находят факт
    # через словарь (этап 13): «что такое сити» с парой «сити = столица»
    # и фактом «столица» больше не слепая. Правило закрытия — то же,
    # что у «запомни» (mind.answered).
    closed = remind.close_answered(state)
    answer = "Синонимы запомнены: «{}» = «{}» (в обе стороны).".format(
        " ".join(one.split()), " ".join(other.split())
    )
    if closed:
        answer += " Эта пара закрыла {}.".format(remind.closed_zones(closed))
    return answer


def cmd_synonyms(args: str, state: AppState) -> str:
    """синонимы: список пар вашего словаря синонимов."""
    if state.synonyms.count() == 0:
        return "Синонимов нет: «синоним слово = слово» добавит первую пару."
    lines = ["Синонимы пользователя ({}):".format(state.synonyms.count())]
    lines += ["— {} = {}".format(one, two) for one, two in state.synonyms.items()]
    lines.append("Удалить пары со словом: «несиноним слово».")
    return "\n".join(lines)


def cmd_unsynonym(args: str, state: AppState) -> str:
    """несиноним слово: удалить пары синонимов с этим словом."""
    word = args.strip()
    if not word:
        return "Формат: несиноним слово"
    if state.synonyms.forget(word):
        return "Пары со словом «{}» удалены из словаря синонимов.".format(word)
    return "Синонимов со словом «{}» не было.".format(word)


def cmd_notruth(args: str, state: AppState) -> Optional[str]:
    """неправда [тройка]: откатить вывод или разрешить спор речью.

    Этап 50 (ступень R1): «неправда» — откат последнего вывода Агни
    (удаляется из памяти, слово запоминается контрпримером, счётчик
    «откаты выводов» растёт; не вывод — честное «это не мой вывод»).

    Этап 210 (ревизия 19 разбора): «неправда» с ХВОСТОМ-тройкой — не
    команда отката, а РАЗРЕШЕНИЕ СПОРА речью: «неправда что кит это
    рыба» — пользователь отрицает СТОРОНУ спора, названную в вопросе
    «какой из них верен». Прежнее поведение было паразитом: команда
    съедала фразу ДО мышления и отвечала «откатывать нечего», спор
    жил вечно (единственный выход — «забудь» с точным ключом памяти).
    Хвост разбирает disputesolve (ветвь мышления): пустой хвост —
    прежний откат, хвост-отрицание — None (фраза уходит мышлению).
    """
    from ..core import disputesolve

    if args.strip() and disputesolve.denial(
            "неправда {}".format(args.strip())) is not None:
        return None  # фраза-отрицание стороны — путь мышления, не команды
    if not (state.last_reason or "").startswith("мой вывод по аналогии"):
        return ("Это не мой вывод — откатывать нечего. Так я отвечаю только "
                "тем, что вывел сам; ваши факты и уроки я не трогаю.")
    # Слово вывода — из причины «мой вывод по аналогии: берлин = столица».
    tail = state.last_reason.split(":", 1)[1].strip()
    word = tail.split("=", 1)[0].strip()
    feature = state.memory.get_fact(word)
    state.memory.forget(word)
    state.counterexamples.note(word, feature or "")
    state.counters.bump("откаты выводов")
    # Этап 96 (ступень R10 — статистика методов): поправка вида —
    # событие «этот вид знания не оправдался»; систематические
    # поправки остужают вид (methodstats.cooled — Агни сам перестаёт
    # вписывать такие выводы, «статус» честно называет числа).
    state.stats.note_correction(answerkind.SELF_DERIVED)
    return ("Вы правы, откатываю: «{} = {}» был моим выводом, а не фактом. "
            "Я запомнил контрпример и больше не сделаю этот вывод. "
            "Научите меня верному: просто скажите «{} это …» — я запомню "
            "из разговора.".format(word, feature, word))
