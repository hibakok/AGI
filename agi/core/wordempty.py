# -*- coding: utf-8 -*-
"""Пустая карта слова: «не знаю» с профилями и догадкой (этап 15+).

Вынесено из wordsummary.py по потолку строк методики (гигиена
этапа 295 — сводка доросла до потолка обёртками врат знания;
прецеденты — twintail.py из absorbtwin, reflection.py из repl):
СЕМЬЯ ПУСТОЙ КАРТЫ — отдельная ветвь сводки о слове.

Что здесь живёт: карта слова без прямого знания (фактов, связей,
синонимов, правил, уроков, упоминаний нет) — «Про «X» я пока
ничего не знаю» дописывается профилями понятия (поле, этап 151)
и нейро-основы (векторы, этап 180), догадкой порождения (этап
192), слепыми зонами и подсказкой научить. Логика и тексты
прежние до буквы — перенос без изменений смысла (живая батарея
этапа 247 держит поведение сводки).

Правила честности (те же, что до переноса):

- профили — «вывод, не факт» (ассоциация не знание), уверенность
  «не уверен»;
- догадка порождения (embedspeak.guess, вид «сводка») звучит
  после профилей и оставляет ожидание сверки (этап 200: старое
  знание — профили — догадке не засчитывается);
- остывший вид (outcome.cooled, этап 246) достройками умолкает —
  вид передаётся порождению;
- зоны — карта пробелов, не знание: показываются честно с
  подсказкой фильтра;
- пустое знание без профилей — «знания нет» (без выдуманных
  источников в причине).

Модуль знает разделы сводки (wordsummary — отложенным импортом,
без цикла: он зовёт профили _profile_lines/_embed_profile_lines
и подсказку _remember_hint), порождение (embedspeak) и состояние;
ни про консоль, ни про маршрут, ни про хранение он не знает.

Кирпичики модуля (по методике: вход, выход, функция):

- empty_map(phrase, word, reason, zone, state) -> (текст,
  причина, уверенность) — пустая карта слова: «не знаю»
  + профили + догадка + зоны + подсказка (выбор форм — там же).
"""

from __future__ import annotations

from typing import List, Tuple

from . import embedspeak
from .state import AppState


def empty_map(phrase: str, word: str, reason: str, zone: List[str],
              state: AppState) -> Tuple[str, str, str]:
    """Пустая карта слова: (текст, причина, уверенность).

    Профиль понятия (этап 151, шаг 2 столпа): прямого знания нет —
    у слова всё равно есть смысл из опыта: соседи по полю и знание
    о них честно дописываются к «не знаю» (пометка «вывод, не факт»,
    уверенность прежняя «не уверен» — ассоциация не знание). Поля
    нет — текст прежний до буквы. Этап 180 (шаг 3 столпа
    «Обучаемая основа»): тот же «не знаю» дописывается и профилем
    НЕЙРО-ОСНОВЫ — соседи-векторы и знание о них (похожесть
    контекстов, а не только прямые встречи); источники названы
    оба — человек видит, откуда догадка.
    Догадка (этап 192, шаг 6 столпа «Порождение»): «не знаю»
    достраивается продолжением мысли — seed фразы сводки — само
    слово вопроса; материала нет — строки догадки нет (текст
    прежний до буквы). Этап 246: вид ветви передаётся порождению —
    остывший вид достройками умолкает. Этап 200 (шаг 3б): хвост
    догадки оставляет ожидание сверки — свёрка считает только
    свежие слова нового ответа.
    """
    from . import wordsummary

    profile = wordsummary._profile_lines(word, state)
    vectors = wordsummary._embed_profile_lines(word, state)
    guessed = embedspeak.guess(phrase, state, kind="сводка")
    if guessed is not None:
        state.guess.note(phrase, guessed,
                         "\n".join(profile + vectors))
    if not zone:
        lines = ["Про «{}» я пока ничего не знаю.".format(word)]
        lines += profile
        lines += vectors
        if guessed is not None:
            lines.append(embedspeak.line(guessed))
        lines.append(wordsummary._remember_hint(word))
        if not profile and not vectors:
            return "\n".join(lines), reason + " — знания нет", "не уверен"
        notes = _notes(profile, vectors)
        return "\n".join(lines), \
            reason + " ({})".format(" + ".join(notes)), "не уверен"
    if not profile and not vectors:
        lines = ["Про «{}» я пока ничего не знаю — есть только слепые зоны "
                 "со словом:".format(word)]
        lines += zone
        if guessed is not None:
            lines.append(embedspeak.line(guessed))
        lines.append(wordsummary._remember_hint(word))
        return "\n".join(lines), reason + " (зоны)", "не уверен"
    lines = ["Про «{}» я пока ничего не знаю.".format(word)]
    lines += profile
    lines += vectors
    if guessed is not None:
        lines.append(embedspeak.line(guessed))
    lines.append("Слепые зоны со словом «{}»:".format(word))
    lines += zone
    lines.append(wordsummary._remember_hint(word))
    notes = _notes(profile, vectors)
    return "\n".join(lines), \
        reason + " (зоны + {})".format(" + ".join(notes)), "не уверен"


def _notes(profile: List[str], vectors: List[str]) -> List[str]:
    """Источники пустой карты для причины: поле и/или нейро-основа."""
    notes = []
    if profile:
        notes.append("ассоциации поля")
    if vectors:
        notes.append("соседи нейро-основы")
    return notes
