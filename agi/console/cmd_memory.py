"""Команды памяти (группа «Память»): запомни / вспомни / забудь / память.

Вынесены из console/commands.py по прецеденту core/reflexes.py (файл
упёрся в лимит 500 строк, этап 14 docs/ROADMAP.md): реестр COMMANDS
остался тонким — он лишь импортирует готовые обработчики отсюда.
Функции и поведение те же, что были в commands.py; новое место —
чтобы реестр продолжал расти, не упираясь в потолок.
"""
from __future__ import annotations

from ..core.state import AppState
from . import learn


def cmd_remember(args: str, state: AppState) -> str:
    """запомни ключ = значение: сохранить факт в память."""
    if "=" not in args:
        return "Формат: запомни ключ = значение"
    key, _, value = args.partition("=")
    key, value = key.strip(), value.strip()
    if not key or not value:
        return "Ключ и значение не должны быть пустыми."
    state.memory.set_fact(key, value)
    # Факт закрывает слепые зоны, которые теперь отвечаются им (этап 13):
    # подсказка «чему научиться» советует закрывать зоны фактами — теперь
    # они правда закрываются. Факт по одному слову зону не закрывает:
    # фраза целиком всё ещё без ответа (правило — mind.answered).
    closed = learn.close_answered(state)
    answer = "Запомнено: {} = {}.".format(key, value)
    if closed:
        answer += " Этот факт закрыл {}.".format(learn.closed_zones(closed))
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
