"""Команды консоли: реестр «имя → описание + обработчик».

Добавить команду — три маленьких действия:
    1) написать функцию-кирпичик cmd_имя(args, state) -> str;
    2) добавить Command(...) в список COMMANDS;
    3) описать её в docs/CODE_MAP.md.
Больше нигде менять не нужно: справка и проверки подхватят сами.
"""
from __future__ import annotations

from collections import namedtuple
from typing import List, Optional

from ..core import identity, reliability
from ..core.selfcheck import run_checks, summary
from ..core.state import AppState
from ..system import info
from . import cmd_memory, history, learn

# Ответ-сигнал «пользователь просит выйти» (сравнивается по is).
EXIT_REPLY = "__ВЫХОД__"

# Команда: варианты имён, описание для «помощь», группа (тема справки),
# функция-обработчик. Группа задаётся рядом с командой — добавление новой
# команды по-прежнему одно изменение в одном месте.
Command = namedtuple("Command", ["names", "description", "group", "handler"])

# Порядок групп в справке: сверху вниз.
GROUP_ORDER = (
    "Диалог",
    "Память",
    "Обучение",
    "Правила",
    "Цели",
    "Самонаблюдение",
    "Программа",
)


def cmd_help(args: str, state: AppState) -> str:
    """помощь [тема]: список команд (всех или одной группы)."""
    return help_text(args.strip())


def cmd_whoami(args: str, state: AppState) -> str:
    """кто ты: рассказ о себе."""
    return identity.about()


def cmd_learn_what(args: str, state: AppState) -> str:
    """чему научиться [N | слова | N = ответ]: карта слепых зон.

    Этап 11 docs/ROADMAP.md. Без аргументов — список зон с подсказками
    («чему научиться»). «чему научиться N» — раскрыть зону номер N:
    фраза + частичное знание по её словам (этап 13: знакомые слова
    с фактами и незнакомые — учить не вслепую) + готовое правило из
    слов зоны (этап 14) + способ закрытия. «чему научиться N = ответ» —
    закрыть зону N уроком сразу из списка. «чему научиться <слова>» —
    фильтр: только зоны, содержащие все эти слова (этап 14 — зоны
    под рукой, кирпичик learn.zones_word).
    """
    rest = args.strip()
    # Отбрасываем слово «научиться» (приглашение «чему научиться 1 …»).
    if rest.lower().startswith("научиться"):
        rest = rest[len("научиться"):].strip()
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


def cmd_status(args: str, state: AppState) -> str:
    """статус: самопроверка и состояние программы."""
    checks = run_checks()
    user_lines, agent_lines = state.journal.stats()
    # Пометка статуса: «+ » — всё хорошо (зелёный), «! » — есть проблемы
    # (красный). При печати пометка убирается, в журнал не попадает (ui.plain).
    mark = "+ " if all(one.ok for one in checks) else "! "
    lines = [
        "Состояние:",
        mark + "самопроверка: " + summary(checks),
        "— время работы: " + info.uptime_string(state.born_monotonic),
        "— фактов в памяти: {} (моих выводов: {})".format(
            state.memory.count(), state.memory.count_kind("вывод")),
        "— выученных уроков: {}".format(state.lessons.count()),
        "— слепых зон (чему научиться): {} (спрашиваний: {})".format(
            state.gaps.count(), state.gaps.total()
        ),
        "— правил пользователя: {}".format(state.scripts.count()),
        "— своих выводов: {} (откаты: {}, контрпримеры: {})".format(
            state.memory.count_kind("вывод"),
            state.counters.value("откаты выводов"),
            state.counterexamples.count()),
        # Этап 51 (учёба на поправках): остывший признак назван честно —
        # Агни видит, какой вид выводов ошибался, и что сам он выводов
        # с ним больше не делает (только показывает кандидата).
        *cooled_lines(state),
        "— пар синонимов: {}".format(state.synonyms.count()),
        "— целей в списке: {} (незавершённых: {})".format(
            state.goals.count(), state.goals.open_count()
        ),
        "— в этой сессии: моих ответов {}, команд {}, фраз {} (без ответа: {})".format(
            agent_lines,
            state.counters.value("команды"),
            state.counters.value("фразы"),
            state.counters.value("без ответа"),
        ),
        "— качество моих ответов: " + _confidence_line(state),
        # Этап 28 (динамика во времени): сравнение с прошлой встречей —
        # самооценка, растянутая во времени (пусто — сравнивать не с чем).
        *history.status_lines(state),
        "— строк в журнале: {}".format(state.journal.count()),
        "— окружение: {}, {}".format(info.python_string(), info.platform_string()),
    ]
    failed = [one.name for one in checks if not one.ok]
    if failed:
        lines.append("! проблемы: " + ", ".join(failed))
    return "\n".join(lines)


def cmd_diary(args: str, state: AppState) -> str:
    """дневник: краткий отчёт о текущей сессии."""
    user_lines, agent_lines = state.journal.stats()
    entries = state.journal.last_entries()
    lines = [
        "Дневник сессии:",
        "— начата: " + info.now_string(),
        "— длится: " + info.uptime_string(state.born_monotonic),
        "— реплик обменяно: {}".format(user_lines + agent_lines),
        "— команд выполнено: {}".format(state.counters.value("команды")),
        "— фраз обработано: {} (остались без ответа: {})".format(
            state.counters.value("фразы"),
            state.counters.value("без ответа"),
        ),
        "— качество моих ответов: " + _confidence_line(state),
        # Этап 29 (динамика во времени, шаг 2): рост по истории встреч —
        # тренд последних встреч, а не только сравнение с прошлой.
        *history.diary_lines(state),
        "— слепых зон с прошлых встреч: {} (спрашиваний: {})".format(
            state.gaps.count(), state.gaps.total()
        ),
        "— слепых зон закрыто за эту встречу: {}".format(
            state.counters.value("закрыто зон")
        ),
    ]
    if entries:
        lines.append("— последние реплики:")
        lines += ["  " + one for one in entries]
    else:
        lines.append("— пока ни одной реплики.")
    return "\n".join(lines)


# Уровни уверенности ответа — в порядке от твёрдого к шаткому (этап 19,
# самооценка надёжности; этап 28 — единое место порядка в ядре:
# core/reliability.py — долей пользуются и «статус» с «дневником»,
# и итог встречи в истории встреч). Счётчики с этими именами заполняет
# цикл диалога (repl.note_answer): имя счётчика — сам уровень уверенности.
CONFIDENCE_LEVELS = reliability.CONFIDENCE_LEVELS


def cooled_lines(state: AppState) -> List[str]:
    """Строки «статуса» об остывших признаках (этап 51, учёба на поправках).

    Кирпичик честной самооценки: контрпримеры группируются по признаку
    отвергнутого вывода, и признак с числом отвергнутых >= COOL_AFTER
    (analogy) честно называется остывшим — «предлагаю, но не делаю
    выводов сам». Порядок устойчив: по числу отвергнутых (больше —
    выше), при равенстве — алфавит признаков. Пустой список —
    остывших признаков нет (статус не шумит).
    """
    from ..core import analogy

    counts: dict = {}
    for _word, feature in state.counterexamples.items():
        counts[feature] = counts.get(feature, 0) + 1
    lines = []
    for feature, count in sorted(counts.items(),
                                 key=lambda item: (-item[1], item[0])):
        if count < analogy.COOL_AFTER:
            continue
        lines.append(
            "— признак «{}» ошибался {} — предлагаю, но не делаю выводов сам"
            .format(feature, _times_word(count)))
    return lines


def _times_word(count: int) -> str:
    """«раз» в нужной форме: 1 раз, 2 раза, 5 раз (этап 51).

    Кирпичик русской грамматики (как learn._times_word): смотрим
    остаток всего числа, а не последнюю цифру — «11 раз» и «21 раз»
    требуют разной логики.
    """
    if count % 100 in (11, 12, 13, 14):
        return "{} раз".format(count)
    if count % 10 == 1:
        return "{} раз".format(count)
    if 2 <= count % 10 <= 4:
        return "{} раза".format(count)
    return "{} раз".format(count)


def _reliability_part(state: AppState) -> str:
    """Доля надёжности встречи: «— надёжность 33%» (пусто — ответов ещё нет).

    Кирпичик этапа 21 (самооценка надёжности, доля): счётчики уровней
    (этап 19) и так показывают качество ответов встречи, а доля сводит
    их в одну понятную меру — процент уверенных ответов от всех ответов.
    Честность та же: до первого ответа доля не появляется вовсе (не 0%),
    «скорее уверен» и «не уверен» в долю не засчитываются — честнее
    назвать твёрдым только «уверен». Считает доля теперь ядро
    (core/reliability.py, этап 28): правилом доли пользуются и «статус»
    с «дневником», и итог встречи в истории встреч.
    """
    share = reliability.share(state)
    if share is None:
        return ""
    return " — надёжность {}%".format(share)


def _confidence_line(state: AppState) -> str:
    """Строка качества ответов встречи: «уверен N, скорее уверен M, не уверен K
    — надёжность P%».

    Кирпичик этапа 19 (самооценка надёжности): собирает счётчики
    уверенности в одну строку для «статуса» и «дневника» — Агни видит
    качество своих ответов этой встречи. Уровни — в порядке от твёрдого
    к шаткому, а не по алфавиту: строка читается как шкала. Этап 21
    дописывает в конец честную долю надёжности (процент уверенных
    ответов от всех — кирпичик _reliability_part); до ответов доля
    не появляется — строка остаётся честно нулевой.
    """
    counts = ", ".join("{} {}".format(level, state.counters.value(level))
                       for level in CONFIDENCE_LEVELS)
    return counts + _reliability_part(state)


def cmd_why(args: str, state: AppState) -> str:
    """почему: объяснить, откуда взялся последний ответ."""
    if state.last_reason is None:
        return ("В этой сессии ещё не было моих ответов. Спросите что-нибудь — "
                "потом «почему» объяснит, откуда ответ.")
    return "Последний ответ возник так: {}.\nУверенность: {}.".format(
        state.last_reason, state.last_confidence
    )


def cmd_time(args: str, state: AppState) -> str:
    """время: текущие дата и время."""
    return "Сейчас " + info.now_string() + "."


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
    closed = learn.close_answered(state)
    answer = "Синонимы запомнены: «{}» = «{}» (в обе стороны).".format(
        " ".join(one.split()), " ".join(other.split())
    )
    if closed:
        answer += " Эта пара закрыла {}.".format(learn.closed_zones(closed))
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


def cmd_when(args: str, state: AppState) -> str:
    """когда слова = ответ: правило «слова в речи — ответ»."""
    if "=" not in args:
        return "Формат: когда слова = ответ (правило сработает, если все слова прозвучат в речи)"
    condition, _, reply = args.partition("=")
    if not state.scripts.add(condition, reply):
        return "Слова условия и ответ не должны быть пустыми."
    # Правило закрывает слепые зоны, содержащие слова условия (этап 12,
    # частотный анализ): зона со словами условия больше не слепая —
    # правило отвечает на неё, как и на любую другую такую речь.
    # Закрытые зоны приплюсовываются к прогрессу встречи (этап 14).
    closed = state.gaps.resolve_matching(condition.split())
    learn.note_closed(state, closed)
    answer = "Правило запомнено: когда «{}» -> «{}».".format(
        " ".join(condition.split()), " ".join(reply.split())
    )
    if closed:
        answer += " Оно закрыло {}.".format(learn.closed_zones(closed))
    return answer


def cmd_rules(args: str, state: AppState) -> str:
    """правила: список правил пользователя."""
    if state.scripts.count() == 0:
        return "Правил нет: «когда слова = ответ» добавляет первое."
    lines = ["Правила пользователя ({}):".format(state.scripts.count())]
    lines += ["— когда {} -> {}".format(condition, reply)
              for condition, reply in state.scripts.items()]
    lines.append("Отменить правило: «отмени слова условия».")
    return "\n".join(lines)


def cmd_cancel(args: str, state: AppState) -> str:
    """отмени слова условия: удалить правило."""
    condition = args.strip()
    if not condition:
        return "Формат: отмени слова условия"
    if state.scripts.forget(condition):
        return "Правило «{}» отменено.".format(condition)
    return "Правила «{}» не было.".format(condition)


def cmd_goal_add(args: str, state: AppState) -> str:
    """цель добавь текст: добавить цель в список."""
    number = state.goals.add(args)
    if number == 0:
        return "Формат: цель добавь текст цели"
    return "Цель добавлена: №{} — {}.".format(number, args.strip())


def cmd_goals_list(args: str, state: AppState) -> str:
    """цели: список всех целей с отметками."""
    if state.goals.count() == 0:
        return "Целей нет: список пуст."
    lines = ["Ваши цели ({}):".format(state.goals.count())]
    for number, text, done in state.goals.items():
        mark = "[x]" if done else "[ ]"
        lines.append("— №{} {} {}".format(number, mark, text))
    open_count = state.goals.open_count()
    if open_count:
        lines.append("Незавершённых: {}. Отметить: «цель готово N».".format(open_count))
    return "\n".join(lines)


def cmd_goal_done(args: str, state: AppState) -> str:
    """цель готово N: отметить цель выполненной."""
    number = _parse_number(args)
    if number is None:
        return "Формат: цель готово N (N — номер цели из списка «цели»)."
    if not state.goals.mark_done(number):
        return "Цели с номером {} нет (посмотрите «цели»).".format(number)
    text = state.goals.items()[number - 1][1]
    return "Цель №{} выполнена: {}.".format(number, text)


def _parse_number(text: str) -> Optional[int]:
    """Число из текста или None (для «цель готово N»)."""
    cleaned = text.strip()
    return int(cleaned) if cleaned.isdigit() else None


# Подкоманды «цель»: слово → обработчик (args уже без слова «цель»).
_GOAL_SUB = {
    "добавь": cmd_goal_add,
    "готово": cmd_goal_done,
}


def cmd_goal(args: str, state: AppState) -> str:
    """цель: маршрутизатор подкоманд (добавь / готово)."""
    sub, _, rest = args.strip().partition(" ")
    handler = _GOAL_SUB.get(sub.lower())
    if handler is None:
        return "Формат: цель добавь текст — добавить; цель готово N — отметить."
    return handler(rest, state)


def cmd_notruth(args: str, state: AppState) -> str:
    """неправда: откатить последний вывод Агни (этап 50, ступень R1).

    Вывод обязан уметь быть отвергнутым: пользователь говорит
    «неправда» — последний факт-вывод удаляется из памяти, слово
    запоминается как контрпример (тот же признак больше не кандидат
    для этого слова — вывод не упрямится), счётчик «откаты выводов»
    растёт. Не вывод — честное «это не мой вывод» (факт пользователя
    не трогаем: он главный).
    """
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
    return ("Вы правы, откатываю: «{} = {}» был моим выводом, а не фактом. "
            "Я запомнил контрпример и больше не сделаю этот вывод. "
            "Научите меня верному: «запомни {} = …».".format(word, feature, word))


def cmd_exit(args: str, state: AppState) -> str:
    """выход: завершить программу."""
    return EXIT_REPLY


COMMANDS: List[Command] = [
    Command(("помощь", "help", "?", "справка"), "список команд (всех или темы)",
            "Программа", cmd_help),
    Command(("кто", "about", "whoami"), "кто я такой", "Диалог", cmd_whoami),
    Command(("чему", "learnwhat"), "чему научиться: показать слепые зоны",
            "Обучение", cmd_learn_what),
    Command(("статус", "status"), "самопроверка и состояние",
            "Самонаблюдение", cmd_status),
    Command(("дневник", "diary"), "краткий отчёт о текущей сессии",
            "Самонаблюдение", cmd_diary),
    Command(("почему", "why"), "откуда взялся последний ответ",
            "Самонаблюдение", cmd_why),
    Command(("время", "time"), "текущие дата и время", "Диалог", cmd_time),
    Command(("запомни", "remember"), "запомнить факт: запомни ключ = значение",
            "Память", cmd_memory.cmd_remember),
    Command(("вспомни", "recall"), "вспомнить факт по ключу", "Память", cmd_memory.cmd_recall),
    Command(("забудь", "forget"), "удалить факт по ключу", "Память", cmd_memory.cmd_forget),
    Command(("память", "memory"), "список всех фактов", "Память", cmd_memory.cmd_memory),
    Command(("научи", "teach"), "обучить: научи фраза = ответ",
            "Обучение", cmd_teach),
    Command(("уроки", "lessons"), "список выученных фраз и ответов",
            "Обучение", cmd_lessons),
    Command(("разучи", "unlearn"), "удалить урок: разучи фраза",
            "Обучение", cmd_unlearn),
    Command(("синоним", "synonym"), "синоним: синоним слово = слово",
            "Обучение", cmd_synonym),
    Command(("синонимы", "synonyms"), "список пар синонимов",
            "Обучение", cmd_synonyms),
    Command(("несиноним", "unsynonym"), "удалить синонимы слова: несиноним слово",
            "Обучение", cmd_unsynonym),
    Command(("когда", "when"), "правило: когда слова = ответ", "Правила", cmd_when),
    Command(("правила", "rules"), "список ваших правил", "Правила", cmd_rules),
    Command(("отмени", "cancel"), "удалить правило: отмени слова условия",
            "Правила", cmd_cancel),
    Command(("цель", "goal"), "цель: добавь текст / готово N (см. «цели»)",
            "Цели", cmd_goal),
    Command(("цели", "goals"), "список ваших целей", "Цели", cmd_goals_list),
    Command(("неправда", "notruth"), "откатить мой последний вывод",
            "Обучение", cmd_notruth),
    Command(("выход", "exit", "quit", "q"), "завершить программу",
            "Программа", cmd_exit),
]

# Быстрый поиск команды по любому из её имён (в нижнем регистре).
INDEX = {name: command for command in COMMANDS for name in command.names}


def try_handle(text: str, state: AppState) -> Optional[str]:
    """Если текст начинается с команды — выполняет её и возвращает ответ.

    Возвращает None, если это не команда (тогда отвечает мышление).
    Возвращаемое EXIT_REPLY означает «завершить диалог» (сравнение по is).
    """
    first, _, rest = text.strip().partition(" ")
    command = INDEX.get(first.lower())
    if command is None:
        return None
    return command.handler(rest.strip(), state)


def _match_group(topic: str) -> Optional[str]:
    """Группа по началу её имени (без учёта регистра) или None.

    «память» и «Пам» найдут группу «Память»; пустая строка ничего не находит.
    """
    if not topic:
        return None
    lowered = topic.lower()
    for group in GROUP_ORDER:
        if group.lower().startswith(lowered):
            return group
    return None


def _group_lines(group: str) -> List[str]:
    """Строки справки для одной группы команд (в порядке реестра)."""
    return ["— {} — {}".format(" / ".join(command.names), command.description)
            for command in COMMANDS if command.group == group]


def help_text(topic: str = "") -> str:
    """Справка по командам: все группы или одна тема (если узнана).

    Тема — начало имени группы без учёта регистра: «помощь память» покажет
    группу «Память». Незнакомая тема — перечень доступных тем.
    """
    if topic:
        group = _match_group(topic)
        if group is None:
            return ("Темы «{}» нет. Доступные темы: {}.".format(
                topic, ", ".join(GROUP_ORDER)))
        lines = ["Команды темы «{}»:".format(group)]
        lines += _group_lines(group)
        lines.append("Другие темы: {}.".format(
            ", ".join(name for name in GROUP_ORDER if name != group)))
        return "\n".join(lines)
    lines = ["Команды (можно писать в любом регистре; «помощь тема» — одна группа):"]
    for group in GROUP_ORDER:
        lines.append("")
        lines.append(group + ":")
        lines += _group_lines(group)
    lines.append("")
    lines.append("Ещё я понимаю простые фразы: привет, как дела, спасибо, пока — "
                "то, чему меня научили («научи»), и ваши правила («когда»).")
    return "\n".join(lines)
