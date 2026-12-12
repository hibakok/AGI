# -*- coding: utf-8 -*-
"""Исходы ответа: сигнал «прошлый ответ не помог» (этап 233).

Столп «Ученик мышления» (Глобальные планы, уровень 10; ревизия 37
docs/Критический разбор.md — по коду и живым пробам ДО правки):
контроль мышления НЕ УЧИТСЯ — порядок ветвей mind.py константа кода,
а живой диалог полон сигналов исхода, которые НИКТО не читает. Живая
проба ДО правки (корпус этапа 230, вопрос «акула дышит чем» трижды):
догадка продолжения звучала ДОСЛОВНО ОДИНАКОВО при каждом повторе
(«жабрами плавает море рыба»), повтор вопроса — очевидное «прошлый
ответ не помог» — не менял НИЧЕГО: ни ответа, ни порядка ветвей,
ни самой догадки. Программа билась в петле, не замечая её. Для
сравнения: у выводов повтор УЖЕ читается (pending, этап 178 —
повтор обещанной фразы становится подтверждением), у зон повтор
СЧИТАЕТСЯ (gaps.note), и только догадка — растущая способность,
претендующая на «голос модели» — была глуха к исходу собственной
речи. Способность, не слышащая «не помогло», не научится говорить
полезно никогда.

Механизм — маленький склад исходов (data/outcome.json), два кирпичика
живого оборота (оба зовёт цикл диалога, repl.turn):

- arrive(фраза) — реплика ПРИШЛА: если прошлый ответ на эту фразу
  нёс ДОГАДКУ порождения (вид из догадочных ветвей), повтор — сигнал
  «не помогло»: промах вида копится по ветвям (сигнал копится ДО
  мышления — повтор известен до ответа, догадка этого оборора
  отступает сразу, не со следующего повтора);
- note(фраза, вид, догадка?) — ответ ПОСТРОЕН: склад помнит, какой
  вид ответил и нёс ли ответ строку догадки (исход следующего
  повтора честен: без догадки повтор — не промах догадки).

Честность сигнала (правила, без ручных ключей — сигнал читается
из самого диалога):

- промах считается ТОЛЬКО для догадочных ветвей (GUESS_KINDS —
  «смысл из опыта» без протокола подтверждения): повтор после
  факта/урока — не промах (знание не виновато в повторе), повтор
  после вывода — подтверждение (pending, этап 178), не промах;
- промах считается ТОЛЬКО если ответ НЕСЁТ догадку (SPEAK_MARK
  строки порождения): повтор после честного «про акула знаю,
  скажите правильный ответ» — не промах догадки — догадки не было;
- отступает ДОГАДКА, не ветвь: знание ветви («про акула я знаю:
  акула это рыба») честно остаётся, умолкает только продолжение
  из нейро-основы — та часть ответа, что была догадкой; умолкшая
  догадка не выдумана и не потеряна: фраза остаётся зоной, ветвь
  зовёт научить правильному ответу (петля «спросил → догадка не
  помогла → зову научить → знание» замыкается вместо петли
  «спросил → та же догадка → спросил»);
- накопление переживает перезапуск: сигнал, прозвучавший
  в одной встрече, отступит догадкой в следующей;
- потолок MAX_ITEMS: склад не растёт от долгого диалога (правило
  раздела 11 METHODOLOGY.md; свежие фразы вытесняют старшие —
  как зоны);
- ОЗУ-режим (проверки): path=None — файлы не трогаются.

Остаток столпа, названный честно: сигнал копится по ветвям, ДЕЙСТВУЕТ
пока одна способность — порождение догадки; расширение набора
(сводка, мнение, выслушивание — ветви, чьи ответы тоже несут
догадку-достройку) и управление ПОРЯДКОМ ветвей по исходам —
следующие шаги столпа («Глобальные планы», уровень 10), каждый —
живой пробой до кода.

Кирпичики модуля (по методике: вход, выход, функция):

- Outcome.arrive(фраза) — повтор пришёл: копит промах вида,
  чей прошлый ответ нёс догадку;
- Outcome.note(фраза, вид, несла?) — ответ построен: помнит вид
  и догадку для исхода следующего повтора;
- Outcome.muted(фраза) -> bool — догадке на этой фразе отступать
  (промахов не меньше MUTE_AFTER; спрашивает порождение —
  embedspeak.guess, одно место рождения всех догадок);
- Outcome.signals() / Outcome.muted_count() / status_line() —
  честная мера («статус»: сколько исходов услышано, на скольких
  фразах догадка отступила).

Модуль — только склад: ни про мышление, ни про консоль он не знает;
вид ответа считает answerkind.kind, строку догадки ищет embedspeak
(эхо-признак ветви: спрашивают их, записывает цикл диалога).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import text

# Виды догадочных ветвей — «смысл из опыта» без протокола подтверждения:
# их ответы программа сама честно помечает no_answer (догадки), и их
# повтор — промах, а не подтверждение и не проверка знания. Префиксы
# причин живут в answerkind._KIND_PREFIXES; набор расширяется шагами
# столпа «Ученик мышления» (каждое расширение — живой пробой ДО кода).
GUESS_KINDS = frozenset((
    "нейро-генерация",   # embedspeak.reply: ответ — вся догадка (190)
    "знакомые слова",    # wordfacts: знание ветви + достройка (191)
    "нейро-ассоциации",  # embedmind: соседи по смыслу (179)
    "ассоциации",        # fieldmind: поле совместной встречаемости (150)
))

# Сколько промахов догадке отступать: ОДИН повтор — уже «не помогло»
# (порог той же природы, что pending: одно обещание — одно
# подтверждение; дважды повторять не help, чтобы догадка услышала).
MUTE_AFTER = 1

# Потолок склада: фраз не больше — свежие вытесняют старшие (как зоны
# gaps: горячее живёт, остывшее уходит; потолок назван в проверках).
MAX_ITEMS = 200


class Outcome:
    """Склад исходов догадки: повторы читаются, догадка отступает."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — склад только в ОЗУ (проверки); иначе — долговременный."""
        self._path = path
        # Прошлый ответ на фразу: {фраза: (вид, несла_догадку)} —
        # контекст исхода следующего повтора; живёт для догадочных
        # ветвей (чужой вид ответил — контекст честно снимается).
        self._last: Dict[str, Tuple[str, bool]] = {}
        # Промахи по ветвям: {фраза: {вид: сколько}} — сигнал исхода;
        # накопление переживает перезапуск, отступание — вечно честно
        # (догадка на ЭТУ фразу уже не помогала — новое правило
        # догадки требует и новой фразы).
        self._misses: Dict[str, Dict[str, int]] = {}
        # Сколько сигналов «не помогло» услышано всего (жизнь склада).
        self._signals = 0
        if self._path is not None:
            self._load()

    # ---- живой оборот ----

    def arrive(self, phrase: str) -> None:
        """Реплика пришла: повтор после ответа с догадкой — сигнал исхода.

        Зывается циклом диалога ДО мышления (repl.turn): повтор известен
        до построения ответа, и догадка ЭТОГО оборота уже отступает.
        Правило честности: прошлый ответ обязан быть догадочного вида
        И нести догадку — иначе повтор не промах (знание не виновато,
        вывод зовёт подтверждение pending, честная тишина — тишина).
        """
        key = text.normalize(phrase)
        if not key:
            return
        prev = self._last.get(key)
        if prev is None:
            return
        kind, guessed = prev
        if not guessed or kind not in GUESS_KINDS:
            return
        row = self._misses.setdefault(key, {})
        row[kind] = row.get(kind, 0) + 1
        self._signals += 1
        self._touch(key)
        self._save()

    def note(self, phrase: str, kind: str, guessed: bool) -> None:
        """Ответ построен: помнит вид и догадку для исхода повтора.

        Зывается циклом диалога ПОСЛЕ мышления (repl.turn). Догадочный
        вид — контекст живёт (переписывается нынешним ответом: исход
        следующего повтора меряет СВЕЖИЙ ответ, не старый); чужой вид
        ответил — контекст снимается (природа ответа сменилась: факт
        больше не вывод, промах догадки к нему не относится).
        """
        key = text.normalize(phrase)
        if not key:
            return
        if kind in GUESS_KINDS:
            self._last[key] = (kind, bool(guessed))
            self._touch(key)
        elif key in self._last:
            del self._last[key]
            self._trim(self._last)
        self._save()

    def muted(self, phrase: str) -> bool:
        """Догадке на этой фразе отступать: промахов не меньше MUTE_AFTER.

        Спрашивает порождение (embedspeak.guess — одно место рождения
        всех догадок: ветвь и достройка, продолжение одно). Промахи
        вечно честны: «моя догадка на ЭТУ фразу уже не помогала»;
        новая фраза (другая формулировка) получает свежую догадку.
        """
        key = text.normalize(phrase)
        if not key:
            return False
        row = self._misses.get(key)
        if not row:
            return False
        return sum(row.values()) >= MUTE_AFTER

    # ---- честная мера ----

    def signals(self) -> int:
        """Сколько сигналов «не помогло» услышано всего."""
        return self._signals

    def misses(self, phrase: str) -> Dict[str, int]:
        """Промахи ветвей на фразу: {вид: сколько} (копия для проверок)."""
        key = text.normalize(phrase)
        return dict(self._misses.get(key, {}))

    def muted_count(self) -> int:
        """На скольких фразах догадка отступила (живёт сейчас)."""
        return sum(1 for row in self._misses.values()
                   if sum(row.values()) >= MUTE_AFTER)

    def status_line(self) -> str:
        """Строка «статуса»: исходы услышаны, отступления живы.

        Сигналов не было — пустая строка: статус не шумит (то же
        правило, что у всех частей состояния).
        """
        if not self._signals:
            return ""
        line = ("сигналов «прошлый ответ не помог»: {}".format(
            self._signals))
        muted = self.muted_count()
        if muted:
            from . import passage  # отложенный импорт: state держит нас,
            # а passage пишет в state — прямой импорт замкнул бы цикл
            # загрузки (прецедент — embed.learn_history).
            line += "; догадка отступила на {} {}".format(
                muted, passage.plural(muted, "фразе", "фразах", "фразах"))
        return line

    # ---- склад ----

    def _touch(self, key: str) -> None:
        """Свежая фраза — в конец (потолок вытесняет остывшее)."""
        for store in (self._last, self._misses):
            if key in store:
                value = store.pop(key)
                store[key] = value
        self._trim(self._last)
        self._trim(self._misses)

    @staticmethod
    def _trim(store: Dict) -> None:
        """Потолок: старшие (первые вставленные) ключи уходят."""
        while len(store) > MAX_ITEMS:
            store.pop(next(iter(store)))

    # ---- хранение ----

    def _save(self) -> None:
        """Сохраняет склад; тихая ошибка не роняет сигнал (ОЗУ жив)."""
        if self._path is None:
            return
        try:
            data = {
                "last": {key: [kind, guessed] for key, (kind, guessed)
                         in self._last.items()},
                "misses": self._misses,
                "signals": self._signals,
            }
            files.write_text(self._path,
                             json.dumps(data, ensure_ascii=False))
        except (OSError, ValueError):
            pass

    def _load(self) -> None:
        """Чтение файла склада: битый или чужой формат — пустой склад."""
        raw = files.read_text(self._path)
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return
        if not isinstance(data, dict):
            return
        last = data.get("last")
        if isinstance(last, dict):
            for key, value in last.items():
                if not isinstance(key, str) or not isinstance(value, list) \
                        or len(value) != 2:
                    continue
                kind, guessed = value
                if isinstance(kind, str) and isinstance(guessed, bool):
                    self._last[text.normalize(key)] = (kind, guessed)
        misses = data.get("misses")
        if isinstance(misses, dict):
            for key, row in misses.items():
                if not isinstance(key, str) or not isinstance(row, dict):
                    continue
                clean: Dict[str, int] = {}
                for kind, count in row.items():
                    if isinstance(kind, str) and isinstance(count, int) \
                            and not isinstance(count, bool) and count >= 1:
                        clean[kind] = count
                if clean:
                    self._misses[text.normalize(key)] = clean
        signals = data.get("signals")
        if isinstance(signals, int) and not isinstance(signals, bool) \
                and signals >= 0:
            self._signals = signals
        self._trim(self._last)
        self._trim(self._misses)
