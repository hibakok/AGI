# -*- coding: utf-8 -*-
"""Мост между живой программой и новым обучаемым умом (agi/mind).

Ум (этап 530) слышит каждую реплику человека и каждый ответ учителя, читает
тексты файлов опыта и спит в паузах диалога. Он ничего не решает в обороте
старого ума: копит собственный опыт, переживает перезапуск и показывает себя
командой «ум». Любая его ошибка гасится здесь — диалог продолжается.

Кирпичики: make(ram) -> Mind (новорождённый или прочитанный с диска);
hear(text, state) — реплика человека; lesson(reply, state) — ответ учителя;
file(text, state) — текст файла опыта; sleep(state) — шаг сна и ленивая запись;
farewell(state) — запись при прощании; cmd_mind(args, state) -> ответ команды.
"""
from __future__ import annotations

from ..system import paths
from .mind import AGENT, FILE, USER, Mind

SAVE_EVERY = 400      # сколько фраз между ленивыми записями на диск
SLEEP_BUDGET = 0.1    # секунд сна на шаг паузы диалога


def make(ram: bool) -> Mind:
    """Создать ум: проверки (ram=True) — только ОЗУ, живая программа — data/ум."""
    mind = Mind(None if ram else str(paths.data_dir() / "ум"))
    if not ram:
        mind.load()
    return mind


def _last(text: str, state) -> None:
    state.mind_last = text


def hear(text: str, state) -> None:
    """Реплика человека: ум слышит её первым."""
    _last(text, state)
    try:
        state.mind.hear(text, USER)
    except Exception:  # noqa: BLE001 — ошибка ума не рвёт диалог
        pass


def lesson(reply: str, state) -> None:
    """Ответ учителя: для ума это урок — он связывает его с вопросом человека."""
    try:
        state.mind.hear(reply, AGENT)
    except Exception:  # noqa: BLE001
        pass


def file(text: str, state) -> None:
    """Текст файла опыта: ум читает его как книгу."""
    try:
        state.mind.hear(text, FILE)
    except Exception:  # noqa: BLE001
        pass


def sleep(state) -> None:
    """Шаг паузы диалога: повторить самые удивившие эпизоды, лениво записать."""
    try:
        state.mind.rehearse(SLEEP_BUDGET)
        if state.mind.dirty and state.mind.since_save >= SAVE_EVERY:
            state.mind.save()
    except Exception:  # noqa: BLE001
        pass


def farewell(state) -> None:
    """Прощание: записать ум, если он учился."""
    try:
        if state.mind.dirty:
            state.mind.save()
    except Exception:  # noqa: BLE001
        pass


def cmd_mind(args: str, state) -> str:
    """ум [слово]: меры ума, его собственный ответ на последнюю реплику и
    соседи слова по смыслу (ум кот)."""
    mind = state.mind
    lines = ["Ум (всё выучено из опыта): " + ", ".join(
        "{} {}".format(value, key) for key, value in mind.status().items()) + "."]
    last = getattr(state, "mind_last", "")
    if last:
        answer, confidence, reason = mind.answer(last)
        if answer:
            lines.append("На «{}» я сама ответила бы: {} (уверенность {:.0%}, {})".format(last, answer, confidence, reason))
        else:
            lines.append("На «{}» у меня своего ответа нет ({}).".format(last, reason))
    word = args.strip()
    if word:
        near = mind.near(word)
        lines.append("По смыслу рядом с «{}»: {}.".format(
            word, ", ".join("{} ({})".format(name, score) for name, score in near) or "пока ничего"))
    return "\n".join(lines)
