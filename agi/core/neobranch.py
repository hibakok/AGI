# -*- coding: utf-8 -*-
"""Ветви порождения и памяти реестра (гигиена этапа 483 — потолок 500 строк skillbranch.py).

Переезд без изменения смысла (прецедент — mindimports.py): три двери
нейро-порождения (этапы 190, 355, 395), ответ предсказанием Потока
(этап 475), память эпизодов (этап 482) и ствол памяти (этап 483).
Реестр (skillreg.BRANCHES) импортирует их отсюда.

Кирпичики: _spoken_branch, _symbolic_branch, _recurrent_branch (фраза ->
догадка словами опыта; с этапа 483 молчат под вопросом со знаком «?»),
_trunk_branch (фраза -> признание услышанного или тема), _recall_branch
(фраза -> ответ по памяти эпизодов), _stream_branch (фраза -> ответ
предсказанием Потока), _bind_branch (фраза -> ответ по связям слов).
"""
from __future__ import annotations

from typing import Optional, Tuple

from . import bindmind, embedspeak, neurovoice, questionspot, recurspeak, streammind, text


def _asked(phrase: str) -> bool:
    """Фраза — вопрос: знак «?» в конце или вопросное слово в любом месте (тот же детектор, что у ствола памяти)."""
    return text.asked(phrase) or questionspot.question_at(text.normalize(phrase).split()) is not None

# Этап 483 (ствол памяти): вопрос со знаком «?», на который память
# молчит, получает честное «не знаю» и зов научить, а не окрошку слов из
# догадки («лёгкими жабрами дышит дышат»). Догадка словами опыта остаётся
# дорогой для фраз без вопроса; предсказание Потока со своими воротами
# уверенности (ветвь «поток») вопрос не забирают. Вопрос узнаётся по знаку
# «?» и по вопросному слову в любом месте (_asked).


def _spoken_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Порождение из нейро-основы: догадка словами опыта (этап 190)."""
    if _asked(phrase):
        return None

    spoken = embedspeak.reply(phrase, state)
    if spoken is None:
        return None
    return spoken[0], spoken[1], spoken[2], "нейро-генерация"

def _symbolic_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Порождение символами: связка слов из распределения опыта (этап 355).

    Фронт «символьная модель без голоса» (ревизия 149 разбора):
    символьная модель (этап 302) училась каждым живым оборотом,
    но ни одна ветвь мышления её не спрашивала. Ветвь — ПОСЛЕ
    словесного порождения: где догадка целыми словами молчит,
    звучит связка, порождённая символами (neurovoice.reply);
    ворота и свёрка — один протокол догадок (embedspeak.guess).
    """
    if _asked(phrase):
        return None

    spoken = neurovoice.reply(phrase, state)
    if spoken is None:
        return None
    return spoken[0], spoken[1], spoken[2], "нейро-генерация"

def _recurrent_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Порождение из состояния: связка слов рекуррентного субстрата
    (ЭТАП 395 — шаг 7 задачи «рекуррентный субстрат», монтаж
    порождения из состояния; живая проба ДО кода — tools/
    probe395_before.py, сцены А–Г).

    Фронт планов части 11 (столп «Самоулучшение структуры»):
    субстрат (этапы 387–393) предсказывал хвостовую правду
    с первой встречи (проба 394), но ни одна ветвь мышления
    его не спрашивала — вопрос «акула дышит чем» получал тишину
    запасного ответа ПРИ ЖИВОМ foresee ['жабрами'] (рана «измеритель,
    не разум», повторение ревизии 5). Ветвь — ПОСЛЕ связки
    символов: иерархия дверей — иерархия встреч (слово индексов
    главнее обобщения, обобщение главнее сходимости форм,
    состояние — честнейшая: чужой субъект молчит, вердикт 394).
    Ворота и свёрка — один протокол догадок (embedspeak.guess:
    пол меры speak_floor, вопросная обвязка ASK_TAIL, эхо —
    recurspeak.speak).
    """
    if _asked(phrase):
        return None

    spoken = recurspeak.reply(phrase, state)
    if spoken is None:
        return None
    return spoken[0], spoken[1], spoken[2], "нейро-генерация"

def _recall_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ по быстрой памяти эпизодов (согласка вопроса с услышанным)."""
    return streammind.recall_reply(phrase, state)

def _trunk_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ствол памяти (этап 483): утверждение услышано и признано; тема — предложениями опыта.

    Стоит в реестре ПЕРЕД «мнением»: факт («киты дышат лёгкими») больше
    не называется мнением человека. Просьбы к инструментам и точные
    определения ствол уступает (streammind.trunk_reply).
    """
    return streammind.trunk_reply(phrase, state)

def _bind_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Связи (этап 519): вопрос отвечает память «слова, сказанные вместе» — знание из одного услышанного."""
    return bindmind.reply(phrase, state)


def _stream_branch(phrase: str, state) -> Optional[Tuple[str, str, str, str]]:
    """Ответ предсказанием единой обучаемой модели (Поток): молчит без опыта."""
    return streammind.reply(phrase, state)
