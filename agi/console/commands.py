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

from ..core import identity
from ..core.state import AppState
from ..system import info
from . import cmd_memory, cmd_learning, remind
# remind — закрытие зон (note_closed, closed_zones) переехало туда
# из learn.py гигиеной этапа 99 (прецедент — cmd_memory.py).
# Гигиена этапа 135 (лимит 500 строк): команды-отчёты «статус» и
# «дневник» с их кирпичиками качества переехали в status.py
# (прецедент — help.py этапа 67+); поведение не менялось.
from .help import help_text  # переэкспорт (гигиена этапа 67+): справка переехала в help.py
from .status import cmd_diary, cmd_status
from ..mind import voice as mind_voice

# Ответ-сигнал «пользователь просит выйти» (сравнивается по is).
EXIT_REPLY = "__ВЫХОД__"

# Команда: имена, описание для «помощь», группа (тема справки), обработчик;
# deprecated=True (этап 125, уровень 7 — шаг 3а) — устаревший псевдоним
# обучения: команда рабочая, но справка её не показывает (путь знания — поток).
Command = namedtuple("Command", ["names", "description", "group", "handler",
                                 "deprecated"], defaults=[False])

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


def cmd_whoami(args: str, state: AppState) -> Optional[str]:
    """кто / кто ты: короткий рассказ о себе (полный список — «что ты умеешь»).

    Этап 65: команда отвечает только на вопрос О СЕБЕ — «кто», «кто ты»,
    «кто ты такой» (первое слово вопроса «ты»/«вы»); «кто столица
    россии» — вопрос о мире: None, фраза уходит мышлению (роли этапа
    65 понимают её сами). Прежде команда перехватывала любой вопрос
    на «кто» — вопрос о сущности не доходил до мышления.
    """
    question = args.strip().lower()
    if question and question.split()[0] not in ("ты", "вы"):
        return None  # вопрос не обо мне — пусть думает мышление
    return identity.about()


def cmd_skills(args: str, state: AppState) -> str:
    """что ты умеешь: полный список умений построчно (этап 52).

    Прежний ответ «кто ты» печатал весь список сразу (стена текста);
    теперь «кто ты» короткий, а подробности живут здесь.
    """
    return identity.skills_text()



def cmd_why(args: str, state: AppState) -> Optional[str]:
    """почему: объяснить, откуда взялся последний ответ.

    Этап 65: канонический вызов — голое «почему» (вопрос о ПОСЛЕДНЕМ
    ответе); «почему москва» — вопрос о мире: None, фраза уходит
    мышлению (роль «почему» этапа 65 отвечает про причину, честно
    отличая знание от объяснения). Прежде команда перехватывала любой
    вопрос на «почему».
    """
    if args.strip():
        return None  # это вопрос, а не просьба объяснить последний ответ
    if state.last_reason is None:
        return ("В этой сессии ещё не было моих ответов. Спросите что-нибудь — "
                "потом «почему» объяснит, откуда ответ.")
    return "Последний ответ возник так: {}.\nУверенность: {}.".format(
        state.last_reason, state.last_confidence
    )


def cmd_time(args: str, state: AppState) -> str:
    """время: текущие дата и время."""
    return "Сейчас " + info.now_string() + "."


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
    remind.note_closed(state, closed)
    answer = "Правило запомнено: когда «{}» -> «{}».".format(
        " ".join(condition.split()), " ".join(reply.split())
    )
    if closed:
        answer += " Оно закрыло {}.".format(remind.closed_zones(closed))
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


def cmd_exit(args: str, state: AppState) -> str:
    """выход: завершить программу."""
    return EXIT_REPLY


COMMANDS: List[Command] = [
    Command(("помощь", "help", "?", "справка"), "список команд (всех или темы)",
            "Программа", cmd_help),
    Command(("кто", "about", "whoami"), "кто / кто ты: короткий рассказ о себе (вопросы «кто …» идут мышлению)",
            "Диалог", cmd_whoami),
    Command(("умеешь", "что ты умеешь", "skills"),
            "что ты умеешь: полный список умений",
            "Диалог", cmd_skills),
    Command(("чему", "learnwhat"), "чему научиться: показать слепые зоны (вопросы «чему …» идут мышлению)",
            "Обучение", cmd_learning.cmd_learn_what),
    Command(("статус", "status"), "самопроверка и состояние",
            "Самонаблюдение", cmd_status),
    Command(("дневник", "diary"), "краткий отчёт о текущей сессии",
            "Самонаблюдение", cmd_diary),
    Command(("почему", "why"), "почему: откуда взялся последний ответ (вопросы «почему …» идут мышлению)",
            "Самонаблюдение", cmd_why),
    Command(("время", "time"), "текущие дата и время", "Диалог", cmd_time),
    Command(("ум", "mind"), "новый обучаемый ум: меры, его собственный ответ на последнюю реплику; ум слово — соседи по смыслу",
            "Самонаблюдение", mind_voice.cmd_mind),
    Command(("запомни", "remember"), "запомнить факт: запомни ключ = значение (или X это Y — тройка)",
            "Память", cmd_memory.cmd_remember, deprecated=True),
    Command(("вспомни", "recall"), "вспомнить факт по ключу", "Память", cmd_memory.cmd_recall),
    Command(("забудь", "forget"), "удалить факт по ключу", "Память", cmd_memory.cmd_forget),
    Command(("память", "memory"), "список всех фактов", "Память", cmd_memory.cmd_memory),
    Command(("тройки", "triples"), "список троек «X — это — Y» (этап 53)",
            "Память", cmd_memory.cmd_triples),
    Command(("научи", "teach"), "обучить: научи фраза = ответ",
            "Обучение", cmd_learning.cmd_teach, deprecated=True),
    Command(("уроки", "lessons"), "список выученных фраз и ответов",
            "Обучение", cmd_learning.cmd_lessons),
    Command(("разучи", "unlearn"), "удалить урок: разучи фраза",
            "Обучение", cmd_learning.cmd_unlearn),
    Command(("синоним", "synonym"), "синоним: синоним слово = слово",
            "Обучение", cmd_learning.cmd_synonym),
    Command(("синонимы", "synonyms"), "список пар синонимов",
            "Обучение", cmd_learning.cmd_synonyms),
    Command(("несиноним", "unsynonym"), "удалить синонимы слова: несиноним слово",
            "Обучение", cmd_learning.cmd_unsynonym),
    Command(("когда", "when"), "правило: когда слова = ответ", "Правила", cmd_when),
    Command(("правила", "rules"), "список ваших правил", "Правила", cmd_rules),
    Command(("отмени", "cancel"), "удалить правило: отмени слова условия",
            "Правила", cmd_cancel),
    Command(("цель", "goal"), "цель: добавь текст / готово N (см. «цели»)",
            "Цели", cmd_goal),
    Command(("цели", "goals"), "список ваших целей", "Цели", cmd_goals_list),
    Command(("неправда", "notruth"), "откатить мой последний вывод",
            "Обучение", cmd_learning.cmd_notruth),
    Command(("выход", "exit", "quit", "q"), "завершить программу",
            "Программа", cmd_exit),
]

# Быстрый поиск команды по любому из её имён (в нижнем регистре).
INDEX = {name: command for command in COMMANDS for name in command.names}

# Многословные имена команд («что ты умеешь»), от длинных к коротким:
# try_handle сначала пробует их целиком — живая фраза «что ты умеешь»
# находит свою команду, хотя первое слово «что» командой не является
# (этап 52).
PHRASE_NAMES = sorted(
    (name for name in INDEX if " " in name),
    key=len, reverse=True)


def try_handle(text: str, state: AppState) -> Optional[str]:
    """Если текст начинается с команды — выполняет её и возвращает ответ.

    Возвращает None, если это не команда (тогда отвечает мышление).
    Возвращаемое EXIT_REPLY означает «завершить диалог» (сравнение по is).
    Этап 52: сначала пробуются многословные имена команд («что ты
    умеешь») — целиком и по началу фразы, от длинных к коротким; потом —
    первое слово, как раньше.
    ЭТАП 313 («ПОВЕЛЕНИЕ МНОЖЕСТВЕННОГО ЧИСЛА»; проба ДО кода —
    tools/probe313_before.py): голова-повеление множественного числа
    приводится к «ты»-форме ДО реестра («запомните соловей = птица» —
    та же команда «запомни»; кирпичик requestform.single_head — то
    же правило, что у мышления: число повеления — не смысл просьбы,
    имена команд словарями чисел не размножаются).
    """
    from ..core.requestform import single_head  # лениво: без цикла импортов

    text = single_head(text)
    cleaned = text.strip().lower()
    for name in PHRASE_NAMES:
        if cleaned == name or cleaned.startswith(name + " "):
            rest = cleaned[len(name):].strip()
            return INDEX[name].handler(rest, state)
    first, _, rest = text.strip().partition(" ")
    command = INDEX.get(first.lower())
    if command is None:
        return None
    return command.handler(rest.strip(), state)


# Показ справки (_match_group, _group_lines, _group_note, help_text —
# включая примечания тем этапа 69 об устаревании команд обучения) переехал
# в console/help.py: гигиена лимита строк, реестр снова упёрся в 500
# (этап 67+); help_text остаётся доступен как commands.help_text —
# переэкспорт выше, у констант (прецедент — cmd_memory/cmd_learning).

