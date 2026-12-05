"""Команды памяти (группа «Память»): запомни / вспомни / забудь / память / тройки.

Вынесены из console/commands.py по прецеденту core/reflexes.py (файл
упёрся в лимит 500 строк, этап 14 docs/ROADMAP.md): реестр COMMANDS
остался тонким — он лишь импортирует готовые обработчики отсюда.
Функции и поведение те же, что были в commands.py; новое место —
чтобы реестр продолжал расти, не упираясь в потолок.

Этап 53 (ступень R2 — шаг 1): «запомни X это Y» пишет тройку — знание
обретает связь (см. core/triples.py); «тройки» показывает структурный
взгляд памяти с видом знания (факт / вывод).
"""
from __future__ import annotations

from ..core import answerkind, bio, factkind, text, triples
from ..core.state import AppState
from . import remind  # закрытие зон — модуль remind (гигиена этапа 99)


def _triple_reply(key: str, value: str) -> str:
    """Строка подтверждения для тройки: «столица — это — главный город».

    Этап 53: подтверждение тройки честно показывает её структуру
    (связь названа), а не маскирует её под пару.
    """
    x, _link, y = triples.from_pair(key, value)
    return "«{}» — {} — «{}»".format(x, triples.LINK, y)


def cmd_remember(args: str, state: AppState) -> str:
    """запомни ключ = значение (или «X это Y»): сохранить факт/тройку."""
    # Этап 53 (ступень R2): «запомни столица это город» — утверждение
    # тройки: связь «это» в ключе меняет смысл записи — знание обретает
    # структуру. Проверка до «=»: «запомни столица это город = столица»
    # записывает тройку со значением Y (лишняя часть после «=» — то же,
    # что писал бы пользователь парой).
    sides = triples.parse(text.normalize(args), None)
    if sides is not None and "=" in args:
        left, _, _right = args.partition("=")
        sides = triples.parse(text.normalize(left), None)
    if sides is not None:
        x, y = sides
        state.memory.set_fact(triples.triple_key(x, y), y)
        state.counters.bump("факты пользователя")
        # Этап 108 (ступень R15 — шаг 1: летопись роста): ваш факт —
        # событие научения; одна строка рядом с местом записи (предмет
        # — тот же кирпичик bio.triple_subject, что у всех троек).
        state.bio.note("ваш факт", bio.triple_subject(x, y))
        closed = remind.close_answered(state)
        answer = "Запомнено (тройка): {}.".format(
            _triple_reply(triples.triple_key(x, y), y))
        if closed:
            answer += " Этот факт закрыл {}.".format(remind.closed_zones(closed))
        # Этап 61 (ступень R3 — шаг 3): новая тройка может спорить со
        # старой («кит это рыба» после «кит это млекопитающее» — разные
        # ключи памяти) — спор честно называется уже в подтверждении,
        # а не молчит до вопроса. Один кирпичик предупреждения на обе
        # ветки записи (ниже — пара).
        note = triples.dispute_note(state.memory, x)
        if note:
            answer += " " + note
        return answer
    if "=" not in args:
        return "Формат: запомни ключ = значение (или запомни X это Y)"
    key, _, value = args.partition("=")
    key, value = key.strip(), value.strip()
    if not key or not value:
        return "Ключ и значение не должны быть пустыми."
    # Этап 50 (ступень R1 — откат при опровержении): «запомни» поверх
    # моего вывода — это опровержение: вывод откатывается (память
    # перезапишется фактом), слово становится контрпримером (тот же
    # признак больше не кандидат), счётчик откатов растёт. Научили
    # тому же значению, что вывод, — подтверждение: контрпримера нет,
    # знание становится фактом пользователя.
    was_inference = (state.memory.kind(text.normalize(key)) == factkind.INFERENCE)
    old_value = state.memory.get_fact(text.normalize(key))
    state.memory.set_fact(key, value)
    state.counters.bump("факты пользователя")
    # Этап 108 (ступень R15 — шаг 1: летопись роста): ваш факт —
    # событие научения (а опровержение моего вывода — тоже рост:
    # честнее стал).
    state.bio.note("ваш факт", "{} = {}".format(
        " ".join(key.split()), " ".join(value.split())))
    if was_inference and old_value is not None and old_value != value:
        state.counterexamples.note(text.normalize(key), old_value)
        state.counters.bump("откаты выводов")
        # Этап 96 (ступень R10 — статистика методов): «запомни» поверх
        # вывода — поправка вида; систематические поправки остужают
        # вид (methodstats.cooled — Агни сам перестаёт вписывать
        # такие выводы, «статус» честно называет числа).
        state.stats.note_correction(answerkind.SELF_DERIVED)
    # Факт закрывает слепые зоны, которые теперь отвечаются им (этап 13):
    # подсказка «чему научиться» советует закрывать зоны фактами — теперь
    # они правда закрываются. Факт по одному слову зону не закрывает:
    # фраза целиком всё ещё без ответа (правило — mind.answered).
    closed = remind.close_answered(state)
    answer = "Запомнено: {} = {}.".format(key, value)
    if was_inference and old_value is not None and old_value != value:
        answer += (" Мой вывод «{} = {}» откатан — теперь это ваш факт."
                   .format(key, old_value))
    if closed:
        answer += " Этот факт закрыл {}.".format(remind.closed_zones(closed))
    # Этап 61: и пара может спорить — с тройкой о том же субъекте
    # («запомни кит = рыба» при «кит это млекопитающее»); тот же
    # кирпичик предупреждения, что у тройки.
    note = triples.dispute_note(state.memory, text.normalize(key))
    if note:
        answer += " " + note
    return answer


def cmd_recall(args: str, state: AppState) -> str:
    """вспомни ключ: вернуть факт из памяти."""
    key = args.strip()
    if not key:
        return "Формат: вспомни ключ"
    value = state.memory.get_fact(key)
    if value is None:
        return "В памяти нет ключа «{}».".format(key)
    return "{} = {}.".format(key, value)


def cmd_forget(args: str, state: AppState) -> str:
    """забудь ключ: удалить факт из памяти."""
    key = args.strip()
    if not key:
        return "Формат: забудь ключ"
    if state.memory.forget(key):
        return "Ключ «{}» удалён из памяти.".format(key)
    return "В памяти нет ключа «{}».".format(key)


def cmd_memory(args: str, state: AppState) -> str:
    """память: список всех фактов."""
    if state.memory.count() == 0:
        return "Память пуста."
    lines = ["Факты в памяти ({}):".format(state.memory.count())]
    lines += ["— {} = {}".format(key, value) for key, value in state.memory.items()]
    return "\n".join(lines)


def cmd_triples(args: str, state: AppState) -> str:
    """тройки: список троек «X — это — Y» с видом знания (этап 53).

    Структурный взгляд памяти (ступень R2): показывает только тройки —
    знание со связью. Вид знания помечается (наследие этапа 49):
    тройка-вывод честно помечена «(мой вывод)».
    """
    found = triples.items(state.memory)
    if not found:
        return ("Троек пока нет: «запомни X это Y» запишет первую "
                "(например, «запомни столица это город»).")
    lines = ["Тройки в памяти ({}):".format(len(found))]
    lines += ["— " + triples.line(triples.triple_key(x, y), y, kind)
              for x, y, _value, kind in found]
    lines.append("Старые пары «ключ = значение» — те же тройки со связью "
                 "«это»; «память» показывает их как раньше.")
    return "\n".join(lines)
