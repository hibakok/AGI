# -*- coding: utf-8 -*-
"""Символьная нейро-модель опыта: порождение текста СИМВОЛАМИ (этап 302).

Столп «Порождение смыслом» (открыт ревизией 100 «Критического
разбора»: глубокий разрыв ревизии 85 — «порождающее ядро — каскад
таблиц встреч, воспроизведение шаблонов — не мышление» — этапами
285–301 ПОЛИРОВАЛСЯ, но не закрывался: каждый новый дефект формы —
симптом ТОЧНЫХ словесных ключей, а не болезнь одного места).

ДО ЭТАПА все порождающие пути программы — таблицы ТОЧНЫХ слов:
двойник воспроизводит СВОИ ответы по встречам видов, догадка
продолжает фразы индексом продолжений слов. Слова, никогда
не звучавшие рядом, не порождаются ВООБЩЕ (живая проба ДО кода —
tools/probe302_before.py: «мурена» знает свой класс, «плывёт»
знакомо по чужим субъектам — сочетание «мурена плывёт» не способен
выдать ни один механизм). Это и есть разрыв ревизии 85 на языке
измеримого: нет порождения НОВОГО, только воспроизведение слышанного.

Символьная модель — первый субстрат, порождающий из РАСПРЕДЕЛЕНИЯ
всего опыта: цепочка символов -> следующий символ (математика —
neurotrain.py; выбор архитектуры — живой замер прототипов сессии
этапа 302: позиционные вложения + скрытый слой дают точность 0.95
на корпусе и ПОРОЖДЕНИЕ НОВЫХ СОЧЕТАНИЙ — «мурена плывёт» из опыта,
в котором эти слова никогда не звучали вместе; «мешок символов»
по образцу embed это не дал — позиция символа есть сама суть формы).

Живой оборот (протокол как у embed): речь пользователя (hear) и
СОБСТВЕННЫЕ ответы (hear_own) учат модель парами «окно -> символ»
с потолком на реплику (живой оборот платит миллисекунды, опыт
накапливается встречами); порождение — neurospeak.py (жадный обход
лучшим символом, честные границы).

Честные границы:
- словарь символов растёт до потолка CHAR_CAP (96: буквы, цифры,
  пробел нормализованной речи — за ним модель честно не учит новое);
- счётчики честны числами (реплик речи, реплик ответов, пар);
- хранение ленивое: раз в FLUSH_EVERY реплик и при прощании (flush);
  битый файл читается пустой моделью — выучится заново из речи;
- модель — мера и субстрат этапа 302: ответ пользователя она пока
  не меняет (прецедент — этап 179 для embed); монтаж порождения
  в ветви мышления — следующие шаги столпа (планы, часть 11).

Модель — ветвь данных (как embed): не знает про консоль и мышление,
только слышит, учится, порождает и помнит себя в файле.
"""
from __future__ import annotations

import json
from typing import List, Optional

from ..system import files
from ..system.files import PathLike
from . import neurotrain, text

# Потолок символов словаря: нормализованная речь — буквы, цифры,
# пробел; 96 хватает на кириллицу с латиницей и цифрами вдвое.
CHAR_CAP = 96

# Потолок пар одного вызова живого оборота: реплика учится ШАГОМ
# по цепи (см. neurotrain.learn_chain) — десятки пар на реплику
# держат оборот в миллисекундах, опыт накапливается встречами.
PAIR_CAP = 16

# Не чаще чем раз в столько РЕПЛИК модель пишется в файл (прецедент —
# FLUSH_EVERY нейро-основы embed).
FLUSH_EVERY = 50

# Пустая граница цепи: пробел в начале и конце — окно не склеивает
# слова разных фраз без границы (журнал своего оборота кончился —
# следующий ответ начинается новым словом, а не хвостом).
EDGE = " "

# Поле файла: версия формата (чужой формат молча читается пустой
# моделью — прецедент embedstore).
FORMAT = "neurogen-1"


class NeuroGen:
    """Символьная нейро-модель: учится на речи, порождает символами."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — модель только в ОЗУ (проверки); иначе — файл."""
        self._path = path
        # Словарь символов: символ -> номер; номера — строки таблиц.
        self._codes = {}
        self._chars: List[str] = []
        # Веса: вложения позиций [позиция][символ] -> EMB чисел;
        # скрытый слой _w1 [HIDDEN][CONTEXT*EMB] (транспонирован —
        # столбец на нейрон), _b1 — его сдвиги; выходы _w2
        # [символ][HIDDEN], _b2 — сдвиги счётов.
        self._table: List[List[List[float]]] = []
        self._w1: List[List[float]] = []
        self._b1: List[float] = []
        self._w2: List[List[float]] = []
        self._b2: List[float] = []
        # Двигатель обучения (математика SGD; пары переживают рестарт
        # файлом — поле «steps», чтобы затухание шага не сбрасывалось).
        self._trainer = neurotrain.Trainer()
        # Честные счётчики: реплик речи, реплик ответов, пар всего.
        self._heard = 0
        self._answered = 0
        self._pairs = 0
        # Грязь: модель менялась с последней записи файла.
        self._dirty = False
        if self._path is not None:
            self._load()

    # ---- живой оборот ----

    def hear(self, phrase: str) -> None:
        """Услышала реплику пользователя: учится парами символов.

        Нормализация — та же, что у всей программы (text.normalize:
        нижний регистр, без знаков, пробелы сжаты): модель учится
        той же речи, которой учится нейро-основа embed. Потолок
        PAIR_CAP пар на реплику — шагом по цепи (живой оборот платит
        миллисекунды). Пустая после нормализации реплика всё равно
        считается услышанной (счётчик честен, как _total у embed).
        ЭТАП 304 (живая проба ДО кода — tools/probe304_before.py,
        диагностика — tools/diag304_seed.py): вопрос-обрезок («щука
        плыв») — главный травитель модели (падение счёта «ё» на 1.18
        из 1.44 всего): пара «плыв -> пробел» — ЛОЖЬ о конце слова.
        С проводом book (модель слов; прецедент — провод hear_own)
        хвост-обрезок ДОСТРАИВАЕТСЯ до живого слова (embedtail.
        complete: «плыв» + «ёт» = «плывёт») и модель учит
        ДОСТРОЕННОЙ фразе — правде языка, а не обрывку; достройки
        нет (модель пуста/слово целое) — прежний путь по сырому
        тексту. Достройка живёт в hear, не в repl: модель учится
        ЛОЖНОМУ концу слова только из обрезков собственной жизни.
        """
        self._heard += 1
        chain = EDGE + text.normalize(phrase) + EDGE
        if not chain.strip():
            self._maybe_flush()
            return
        model = getattr(self, "book", None)
        if model is not None:
            # Ленивый импорт: достройка нужна только живому обороту
            # (путь запуска лёгкий, проверки зовут hear без провода).
            from . import embedtail

            words = text.normalize(phrase).split()
            finished = embedtail.complete(
                phrase, model, self, words[:-1])
            if finished is not None and words:
                # Достроенное слово ЗАМЕНЯЕТ обрезок (не дописывается
                # в хвост): модель учит «щука плывёт», а не двойной
                # «щука плыв плывёт».
                words[-1] = finished
                chain = EDGE + " ".join(words) + EDGE
        before = self._trainer.pairs
        self._trainer.learn_chain(self, chain, PAIR_CAP)
        self._pairs += self._trainer.pairs - before
        self._dirty = True
        self._maybe_flush()

    def hear_own(self, answer: str) -> None:
        """Услышала собственный ответ: учится СМЫСЛУ, не обвязке.

        Собственные ответы — материал двойника (поглощение видов);
        символьная модель учится той же валютой: строка ответа
        нормализуется построчно и склеивается пробелом (многострочный
        ответ — та же цепочка слов, границы строк — границы фраз).
        ЭТАП 304 (столп «Порождение смыслом», монтаж (4); живая
        проба ДО кода — tools/probe304_before.py): сырой ответ на
        53% состоит из ОБВЯЗКИ ветвей («услышал», «в», «это», «я»)
        и ТРАВИТ модель softmax-механикой (один оборот-обрезок
        опускает счёт «ё» после «плыв» и убивает порождение «ёт»);
        теперь hear_own с проводом book (модель слов — провода
        в AppState, прецедент embed.absorb) учит модель ЦЕПОЧКЕ
        СМЫСЛА (neurofeed.meaning_chain): слова с голосом (книга
        происхождения — живая речь и тихие потоки) остаются,
        обвязка срезается; пусто — реплика не учит вовсе (модель
        не учится тишине, счётчик честен). Без провода (прямые
        вызовы проверок) — прежний сырой путь: математика модели
        не зависит от политики потока.
        """
        self._answered += 1
        model = getattr(self, "book", None)
        if model is not None:
            # Ленивый импорт: фильтр смысла нужен только живому
            # обороту (путь запуска лёгкий, проверки зовут hear_own
            # без провода — прежний сырой путь).
            from . import neurofeed

            meaning = neurofeed.meaning_chain(answer, model, self)
            if meaning is None:
                self._maybe_flush()
                return
            chain = EDGE + meaning + EDGE
        else:
            parts = [text.normalize(line)
                     for line in answer.splitlines()]
            chain = EDGE + EDGE.join(part for part in parts if part) \
                + EDGE
            if not chain.strip():
                self._maybe_flush()
                return
        before = self._trainer.pairs
        self._trainer.learn_chain(self, chain, PAIR_CAP)
        self._pairs += self._trainer.pairs - before
        self._dirty = True
        self._maybe_flush()

    def teach_text(self, chain: str, full: bool = False) -> None:
        """Учит готовую цепочку символов (проверки и пробы).

        Живой оборот зовёт hear/hear_own (нормализация и счётчики);
        этот кирпичик — для проверок и консолидации: та же математика
        шага без потолка (full=True) — корпус проверки учится целиком,
        как учился бы живым оборотом за много встреч.
        """
        before = self._trainer.pairs
        self._trainer.learn_chain(self, EDGE + chain + EDGE,
                                  None if full else PAIR_CAP)
        self._pairs += self._trainer.pairs - before
        self._dirty = True

    def next_char(self, context: str) -> Optional[str]:
        """Лучший следующий символ контекста — делегат двигателю.

        Публичный кирпичик порождения: neurospeak обходит цепочку
        этим шагом (вход — нормализованный текст, незнакомый символ —
        честное None).
        """
        return self._trainer.best_char(self, context)

    # ---- честная мера ----

    def heard(self) -> int:
        """Сколько реплик речи услышала модель."""
        return self._heard

    def answered(self) -> int:
        """Сколько собственных ответов услышала модель."""
        return self._answered

    def pairs(self) -> int:
        """Сколько пар обучения пережила модель (мера материала)."""
        return self._pairs

    def chars(self) -> int:
        """Сколько символов живёт в словаре модели."""
        return len(self._chars)

    def status_line(self) -> str:
        """Строка для «статуса» — материал модели честными числами."""
        return ("символов {}, пар {}, реплик речи {} и ответов {}".format(
            len(self._chars), self._pairs, self._heard, self._answered))

    # ---- слова и символы ----

    def knows_char(self, char: str) -> bool:
        """Символ уже в словаре модели (честность «не знаю символа»)."""
        return char in self._codes

    def remember(self, char: str) -> bool:
        """Заводит символ в словарь: вложения позиций малыми числами.

        Потолок CHAR_CAP исчерпан — False (модель перестала учить
        новое; вызовы двигателя на незаведённый символ пропускают
        пару честно). Начальные веса — детерминированный LCG
        двигателя (один порядок опыта — одна модель).
        """
        if char in self._codes:
            return True
        if len(self._chars) >= CHAR_CAP:
            return False
        code = len(self._chars)
        self._codes[char] = code
        self._chars.append(char)
        # Вложения позиций: каждому месту окна — свой малый вектор.
        while len(self._table) < neurotrain.CONTEXT:
            self._table.append([])
        for place in range(neurotrain.CONTEXT):
            while len(self._table[place]) <= code:
                self._table[place].append(
                    self._trainer.seed_vector(neurotrain.EMB))
        # Выходной вектор символа: строка счётов.
        while len(self._w2) <= code:
            self._w2.append(self._trainer.seed_vector(neurotrain.HIDDEN))
            self._b2.append(0.0)
        # Скрытый слой заводится один раз на модель.
        if not self._w1:
            self._w1 = [self._trainer.seed_vector(
                neurotrain.CONTEXT * neurotrain.EMB)
                for _ in range(neurotrain.HIDDEN)]
            self._b1 = [0.0] * neurotrain.HIDDEN
        return True

    # ---- хранение ----

    def flush(self) -> None:
        """Пишет модель в файл при прощании (ленивая запись — честно)."""
        if self._dirty and self._path is not None:
            self._save()

    def _maybe_flush(self) -> None:
        """Ленивая запись: раз в FLUSH_EVERY реплик живого оборота."""
        if (self._heard + self._answered) % FLUSH_EVERY == 0:
            if self._dirty and self._path is not None:
                self._save()

    def _save(self) -> None:
        """Сохраняет модель и счётчики (квантование — четыре знака,
        прецедент embedstore; битая запись не роняет программу)."""
        payload = {
            "формат": FORMAT,
            "chars": list(self._chars),
            "table": [[[round(value, 4) for value in row]
                       for row in place] for place in self._table],
            "w1": [[round(value, 4) for value in row]
                   for row in self._w1],
            "b1": [round(value, 4) for value in self._b1],
            "w2": [[round(value, 4) for value in row]
                   for row in self._w2],
            "b2": [round(value, 4) for value in self._b2],
            "steps": self._trainer.pairs,
            "heard": self._heard,
            "answered": self._answered,
            "pairs": self._pairs,
        }
        files.write_text(self._path, json.dumps(payload, ensure_ascii=False))
        self._dirty = False

    def _load(self) -> None:
        """Читает модель из файла; битый или чужой файл — пустая
        модель (выучится заново из живой речи — потеря не роняет
        программу, прецедент embedstore.load)."""
        try:
            with open(self._path, encoding="utf-8") as stream:
                data = json.load(stream)
        except (OSError, ValueError):
            return
        if not isinstance(data, dict) or data.get("формат") != FORMAT:
            return
        chars = data.get("chars")
        if not isinstance(chars, list):
            return
        # Символы заводятся честным путём remember (вложения —
        # детерминированные, потом перекрываются сохранёнными).
        for char in chars:
            if not self.remember(char):
                break
        self._table = [[[float(value) for value in row]
                        for row in place]
                       for place in data.get("table", [])]
        self._w1 = [[float(value) for value in row]
                    for row in data.get("w1", [])]
        self._b1 = [float(value) for value in data.get("b1", [])]
        self._w2 = [[float(value) for value in row]
                    for row in data.get("w2", [])]
        self._b2 = [float(value) for value in data.get("b2", [])]
        self._trainer.pairs = int(data.get("steps", 0))
        self._heard = int(data.get("heard", 0))
        self._answered = int(data.get("answered", 0))
        self._pairs = int(data.get("pairs", 0))
        # Веса кривой формы (не сходятся с архитектурой) — модель
        # честно пустая: учится заново, а не падает на живом обороте
        # (сброс — напрямую: повторный вызов __init__ ушёл бы
        # в бесконечный _load на том же кривом файле).
        if len(self._w1) != neurotrain.HIDDEN or \
                (self._w1 and len(self._w1[0]) !=
                 neurotrain.CONTEXT * neurotrain.EMB) or \
                len(self._w2) != len(self._chars) or \
                (self._w2 and len(self._w2[0]) != neurotrain.HIDDEN) or \
                len(self._table) != neurotrain.CONTEXT:
            self._codes = {}
            self._chars = []
            self._table = []
            self._w1 = []
            self._b1 = []
            self._w2 = []
            self._b2 = []
            self._trainer = neurotrain.Trainer()
            self._heard = 0
            self._answered = 0
            self._pairs = 0
