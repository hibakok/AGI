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
from . import neurosize, neurotrain, text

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
        # ЭТАП 307 (столп «Порождение смыслом», шаг (5) «ЁМКОСТЬ»;
        # живая проба ДО кода — tools/probe307_before.py, сцена А):
        # ёмкость — ДАННЫЕ модели, не константы кода (до этапа смена
        # HIDDEN выбрасывала файл ЦЕЛИКОМ — проба: пары 240 -> 0);
        # константы двигателя — стартовая ёмкость НОВОЙ модели, файл
        # несёт свою (миграция вместо сброса — прецедент embedsize
        # этапа 239). Размеры весов ниже читаются от сюда.
        self._hidden, self._emb, self._context = neurosize.defaults()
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
        # ЭТАП 306: реплик ПОТОКА ВОСПРИЯТИЯ (имена увиденного
        # и услышанного) — отдельная валюта, как события чувств
        # у embed.events (картинка — не речь).
        self._streamed = 0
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
        # ЭТАП 356 (проба 356, сцены А/Б): вопросная обвязка среза-
        # ется из ЦЕПИ обучения (neurohear.ask_chain — ОДНО место
        # списка ASK_TAIL на порождение и учение). ДО этапа ОДИН
        # вопрос «акула дышит чем» заводил новые символы и 16 пар
        # «дышит -> чем» переворачивали argmax («ж» -> «ч»), ответ
        # строился ПОСЛЕ отравления — живой оборот не мог услышать
        # связку новичка. Срез — обвязка спроса, НЕ смысл (детали —
        # neurohear.py; прецедент — срез обвязки 304).
        from . import neurohear  # лениво: ASK_TAIL — одно место

        chain = EDGE + neurohear.ask_chain(phrase) + EDGE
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
        ЭТАП 304 (столп «Порождение смыслом», монтаж (4); живая проба
        ДО кода — tools/probe304_before.py): сырой ответ на 53%
        состоит из ОБВЯЗКИ ветвей («услышал», «в», «это», «я»)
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

    def hear_stream(self, phrase: str) -> None:
        """Поток восприятия тихо кормит модель: имена увиденного
        и услышанного (этап 306, монтаж (3) столпа; проба ДО кода —
        tools/probe306_before.py: модель была ГЛУХА к потоку чувств,
        единое восприятие требования 5 на субстрате не жило).

        Та же математика, что у речи (learn_chain, потолок PAIR_CAP),
        но ЧЕСТНЫЙ ОТДЕЛЬНЫЙ СЧЁТЧИК _streamed: картинка — не речь
        (та же честность, что у embed.events). Слова потока — та же
        валюта, что у речи: имена картинок, звуки, видео. Мера не
        считается (материал, не экзамен). Пустая цепочка ученика
        не будит: тишина честнее выдумки.
        """
        chain = EDGE + text.normalize(phrase) + EDGE
        if not chain.strip():
            return
        self._streamed += 1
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

    def streamed(self) -> int:
        """Сколько реплик потока восприятия услышала модель (этап 306).

        Имена увиденных картинок, услышанных звуков и просмотренных
        видео — честная мера единого восприятия на субстрате.
        """
        return self._streamed

    def pairs(self) -> int:
        """Сколько пар обучения пережила модель (мера материала)."""
        return self._pairs

    def chars(self) -> int:
        """Сколько символов живёт в словаре модели."""
        return len(self._chars)

    def status_line(self) -> str:
        """Строка для «статуса» — материал модели честными числами."""
        return ("символов {}, пар {}, реплик речи {}, ответов {} "
                "и восприятия {}".format(
                    len(self._chars), self._pairs, self._heard,
                    self._answered, self._streamed))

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
        # ЭТАП 307: размеры читаются от ёмкости модели (данные),
        # не от констант двигателя — мигрированная модель строит
        # новые символы СВОЕЙ ёмкостью.
        while len(self._table) < self._context:
            self._table.append([])
        for place in range(self._context):
            while len(self._table[place]) <= code:
                self._table[place].append(
                    self._trainer.seed_vector(self._emb))
        # Выходной вектор символа: строка счётов.
        while len(self._w2) <= code:
            self._w2.append(self._trainer.seed_vector(self._hidden))
            self._b2.append(0.0)
        # Скрытый слой заводится один раз на модель.
        if not self._w1:
            self._w1 = [self._trainer.seed_vector(
                self._context * self._emb)
                for _ in range(self._hidden)]
            self._b1 = [0.0] * self._hidden
        return True

    # ---- хранение ----

    def flush(self) -> None:
        """Пишет модель в файл при прощании (ленивая запись — честно)."""
        if self._dirty and self._path is not None:
            self._save()

    def _maybe_flush(self) -> None:
        """Ленивая запись: раз в FLUSH_EVERY реплик живого оборота."""
        if (self._heard + self._answered + self._streamed) \
                % FLUSH_EVERY == 0:
            if self._dirty and self._path is not None:
                self._save()

    def _save(self) -> None:
        """Сохраняет модель и счётчики (квантование — четыре знака,
        прецедент embedstore; битая запись не роняет программу).
        ЭТАП 307: файл несёт ЁМКОСТЬ (hidden/emb/context) — смена
        ёмкости переживается миграцией, а не сбросом модели."""
        payload = {
            "формат": FORMAT,
            "hidden": self._hidden,
            "emb": self._emb,
            "context": self._context,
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
            "streamed": self._streamed,
            "pairs": self._pairs,
        }
        files.write_text(self._path, json.dumps(payload, ensure_ascii=False))
        self._dirty = False

    def _load(self) -> None:
        """Читает модель из файла; битый или чужой файл — пустая
        модель (выучится заново из живой речи — потеря не роняет
        программу, прецедент embedstore.load).

        ЭТАП 307 (столп «Порождение смыслом», шаг (5) «ЁМКОСТЬ»;
        живая проба ДО кода — tools/probe307_before.py, сцена А):
        файл несёт ЁМКОСТЬ (hidden/emb/context; старый файл без
        полей читается стартовой — эволюция формата, не слом),
        и веса ДРУГОЙ ёмкости пересеиваются МИГРАЦИЕЙ (копия начала
        + малый шум — прецедент embedsize этапа 239), а не
        выбрасываются: подъём ёмкости больше не стоит пользователю
        всей выученной модели (до этапа смена HIDDEN 40 -> 64
        читала модель ПУСТОЙ — проба: пары 240 -> 0). Символы,
        счётчики и пары переживают смену ЦЕЛИКОМ.
        """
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
        # Ёмкость файла — данные модели (старый файл без полей —
        # стартовая: поведение прежних файлов побитово прежнее).
        try:
            hidden = int(data.get("hidden", self._hidden))
            emb = int(data.get("emb", self._emb))
            context = int(data.get("context", self._context))
        except (TypeError, ValueError):
            return
        if hidden <= 0 or emb <= 0 or context <= 0:
            return
        self._hidden, self._emb, self._context = hidden, emb, context
        # Символы заводятся честным путём remember (вложения —
        # детерминированные, потом перекрываются сохранёнными).
        for char in chars:
            if not self.remember(char):
                break
        try:
            table = [[[float(value) for value in row]
                      for row in place]
                     for place in data.get("table", [])]
            w1 = [[float(value) for value in row]
                  for row in data.get("w1", [])]
            b1 = [float(value) for value in data.get("b1", [])]
            w2 = [[float(value) for value in row]
                  for row in data.get("w2", [])]
            b2 = [float(value) for value in data.get("b2", [])]
        except (TypeError, ValueError):
            # Битые веса — модель честно пустая: учится заново,
            # а не падает на живом обороте (прежняя честность).
            self._reset()
            return
        # МИГРАЦИЯ (этап 307): старые формы пересеиваются в ёмкость
        # файла — копия начала + малый шум; символы и счётчики
        # переживают ЦЕЛИКОМ. Прежняя ёмкость весов читается их
        # собственными формами (table: места/вложения; w1: нейроны).
        # reset — засев миграции с одного начала: один файл даёт одни
        # веса при любой повторной загрузке (детерминизм).
        neurosize.reset()
        old_context = len(table) if table else context
        old_emb = len(table[0][0]) if table and table[0] else emb
        self._table = neurosize.migrate_context(
            neurosize.migrate_table(table, emb), context)
        while len(self._table) < context:
            self._table.append([])
        for place in self._table:
            while len(place) < len(self._chars):
                place.append(self._trainer.seed_vector(emb))
        self._w1, self._b1 = neurosize.migrate_w1(
            w1, b1, hidden, emb, context, old_emb, old_context)
        self._w2 = [neurosize.widen(row, hidden) for row in w2]
        while len(self._w2) < len(self._chars):
            self._w2.append(self._trainer.seed_vector(hidden))
            self._b2.append(0.0)
        self._b2 = list(b2[:len(self._chars)])
        self._trainer.pairs = int(data.get("steps", 0))
        self._heard = int(data.get("heard", 0))
        self._answered = int(data.get("answered", 0))
        # ЭТАП 306: старый файл без поля читается нулём — эволюция
        # формата, не слом (прецедент own_hits у модели себя).
        self._streamed = int(data.get("streamed", 0))
        self._pairs = int(data.get("pairs", 0))

    def _reset(self) -> None:
        """Пустая модель той же ёмкости (битые веса — честный сброс).

        Прямой сброс полей (повторный __init__ ушёл бы в бесконечный
        _load на том же кривом файле — прежний приём жив).
        """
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
        self._streamed = 0
        self._pairs = 0
