# -*- coding: utf-8 -*-
"""Статистика методов ответа: какой источник как отвечал (этап 96, R10 — шаг 1).

Ступень R10 «Самоулучшение методов» (docs/Лестница AGI.md, этаж 3
«Автономия»): система учится учиться. Первый шаг — ЧЕСТНАЯ СТАТИСТИКА
из собственных данных: какой источник знания отвечал и насколько
уверенно, где пользователь поправлял. Статистика переживает
перезапуск (data/methodstats.json) и показывается в «статусе»;
второй шаг R10 (пороги из статистики) строится на ней: вид ответа,
который часто поправляли, остывает — Агни сам перестаёт вписывать
такие выводы и честно говорит об этом (cooled), без правки кода
человеком.

Что считается (всё — из настоящих событий, ничего не выдумано):

- ответов (по виду и уверенности): каждый ответ Агни — note_answer
  из единого места цикла диалога (repl.note_answer), вид ответа
  распознаёт answerkind.kind по причине;
- вписал (только для выводов): Агни сам вписал вывод (review.
  reconsider -> analogy.commit) — note_commit;
- поправок: пользователь отверг вывод («неправда» или «запомни»
  поверх вывода — те же места, что пишут контрпримеры этапа 50) —
  note_correction; поправка вида — событие «этот вид знания не
  оправдался», и она дороже любого ответа.

Остывание вида (первое применение статистики в приоритетах):
поправок не меньше COOL_CORRECTIONS И не меньше трети вписанных
(cooled): два условия честны вместе — три старые поправки на сотню
верных выводов не остужают вид, а систематические — остужают.
Остывший вид Агни сам понижает в приоритете: пересмотр показывает
кандидата, но не вписывает вывод сам (review.reconsider спрашивает
здесь), «статус» честно называет числа. Прецедент — остывание
признака аналогии (этап 51), здесь то же правило на уровень выше:
не признак охладел, а ВИД ответа.

Формат файла data/methodstats.json — словарь видов со счётчиками:

    {"урок": {"ответов": 12, "уверен": 10, "не уверен": 2},
     "мой вывод по аналогии": {"ответов": 5, "не уверен": 5,
                               "вписал": 6, "поправок": 3}}

Правила честности:

- счётчики только растут: статистика опыта не переписывается
  задним числом;
- сохранение ленивое (этап 143, петля R20): события копятся в ОЗУ,
  файл пишется раз в FLUSH_EVERY событий и при прощании (main.run);
  прежде каждый счётчик писал файл целиком — две записи на каждый
  ответ, найдено узким местом собственными часами (slowmap) и
  исправлено самой системой в том же обороте петли;
- потолок MAX_KINDS: файл с миллионом чужих видов читается только
  первыми — память не зависит от величины файла;
- битый файл молча отбрасывается: потеря статистики не роняет
  программу — худшее, что случится, счёт начнётся заново;
- пустая статистика молчит: строк в «статусе» нет, пока ответов
  не было (как пустая карта незнания).

Кирпичик повторяет устройство слепых зон (core/gaps.py) и памяти
о предложенном (core/insights.py): тихие ошибки, ОЗУ без пути —
для проверок. Модуль маленький и самостоятельный: знает только
system/files — ни про память, ни про консоль.
"""
from __future__ import annotations

import json
from typing import Dict, List, Optional

from ..system import files
from ..system.files import PathLike

# Сколько видов помнить: виды ответов — малый устойчивый набор
# (answerkind), потолок защищает память от чужого файла.
MAX_KINDS = 64

# Остывание вида: поправок не меньше COOL_CORRECTIONS И не меньше
# трети вписанных (COOL_SHARE) — систематические поправки остужают,
# единичные древние — нет.
COOL_CORRECTIONS = 3
COOL_SHARE = 3

# Сколько видов показывать в «статусе»: длинные списки утомляют,
# остальные честно считаются числом.
SHOWN_KINDS = 6

# Сколько событий копится в ОЗУ до записи файла (этап 143, петля R20 —
# оборот «находка → правка» по своей карте). До этапа _bump сохранял
# файл на КАЖДЫЙ счётчик, а note_answer растит два (вид и уверенность):
# две записи файла на каждый ответ — профилировщик нашёл 1297 записей
# на 600 реплик стресса (~15% времени оборота). Ленивое сохранение —
# тот же прецедент, что у slowmap (flush по событию), но у статистики
# нет естественного «конца оборота» в ядре: её пишут review, gamemind
# и консоль — поэтому честный потолок СЧЁТЧИКОМ событий: копим в ОЗУ,
# пишем разом. Потолок мал (события редки — один-два на реплику):
# потеря последних событий при падении процесса — та же честная цена,
# что и потеря битого файла (счёт начнётся заново), а прощание
# (main.run) дописывает хвост встречи — переживание не зависит
# от потолка. Пороги остывания (COOL_*) живут в ОЗУ и читаются
# той же секундой — лень на них не влияет.
FLUSH_EVERY = 64

# Счётчики, которые пишет note_answer: вид + уверенность ответов.
_ANSWER = "ответов"
_COMMIT = "вписал"
_CORRECTION = "поправок"

_CONFIDENCES = ("уверен", "скорее уверен", "не уверен")


def _answers_word(count: int) -> str:
    """Слово «ответ» в нужной форме после числа: 1 ответ, 2 ответа, 5 ответов.

    Кирпичик русской грамматики (та же арифметика, что у _times_word
    в unknownmap): показ статистики читается человеком.
    """
    if count % 100 in (11, 12, 13, 14):
        return "ответов"
    if count % 10 == 1:
        return "ответ"
    if 2 <= count % 10 <= 4:
        return "ответа"
    return "ответов"


class MethodStats:
    """Статистика методов ответа по видам: счётчики, остывание, строки."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — статистика только в ОЗУ (так работают проверки);
        иначе — долговременная: грузится при старте, сохраняется
        лениво — не каждое событие пишет файл, а раз в FLUSH_EVERY
        событий (этап 143: две записи на каждый ответ были узким
        местом по собственной карте часов).
        """
        self._path = path
        self._items: Dict[str, Dict[str, int]] = {}
        self._pending = 0
        if self._path is not None:
            self._items = self._parse(files.read_text(self._path))

    def note_answer(self, kind: str, confidence: str) -> None:
        """Считает ответ вида с его уверенностью (repl.note_answer).

        Пустой вид и чужая уверенность честно не считаются: статистика
        не выдумывает событий.
        """
        if not kind or confidence not in _CONFIDENCES:
            return
        self._bump(kind, _ANSWER)
        self._bump(kind, confidence)

    def note_commit(self, kind: str) -> None:
        """Считает вписанный Агни вывод вида (review.reconsider)."""
        if not kind:
            return
        self._bump(kind, _COMMIT)

    def note_correction(self, kind: str) -> None:
        """Считает поправку вида: пользователь отверг вывод (этап 50)."""
        if not kind:
            return
        self._bump(kind, _CORRECTION)

    def count(self, kind: str, counter: str = _ANSWER) -> int:
        """Значение счётчика вида (0 — вида или счётчика нет)."""
        return self._items.get(kind, {}).get(counter, 0)

    def items(self) -> List[str]:
        """Виды по числу ответов (от частых к редким, потом алфавит)."""
        ordered = sorted(self._items,
                         key=lambda kind: (-self.count(kind), kind))
        return ordered

    def cooled(self, kind: str) -> bool:
        """Правда ли, что вид остыл: поправки систематические.

        Два условия вместе: поправок не меньше COOL_CORRECTIONS И не
        меньше трети вписанных. Вписанных нет вовсе, а поправки есть —
        вид остыл (правили выводы, вписанные раньше: метод сомнителен,
        и новые его вписывания начинать не стоит). Вписываний без
        поправок вид не остывает.
        """
        corrections = self.count(kind, _CORRECTION)
        commits = self.count(kind, _COMMIT)
        if corrections < COOL_CORRECTIONS:
            return False
        return corrections * COOL_SHARE >= commits

    def _cool_line(self, kind: str) -> str:
        """Строка об остывшем виде с честными числами."""
        return ("— вид «{}» остыл: поправляли {} раз, вписал {} — "
                "предлагаю кандидата, сам не вписываю (мой опыт, "
                "не настройка)".format(
                    kind, self.count(kind, _CORRECTION),
                    self.count(kind, _COMMIT)))

    def lines(self) -> List[str]:
        """Строки статистики для «статуса»: «» — ответов не было.

        Формат: «— урок: 1 ответ (уверен 1)», для выводов ещё и судьба:
        «— мой вывод по аналогии: 3 ответа — вписал 6, поправили 3».
        Остывшие виды — отдельной честной строкой: статистика не
        молчит о том, что изменила поведение.
        """
        kinds = self.items()
        if not kinds:
            return []
        lines: List[str] = []
        for kind in kinds[:SHOWN_KINDS]:
            answers = self.count(kind)
            text = "— {}: {} {}".format(kind, answers,
                                        _answers_word(answers))
            sure = self.count(kind, "уверен")
            if sure:
                text += " (уверен {})".format(sure)
            commits = self.count(kind, _COMMIT)
            corrections = self.count(kind, _CORRECTION)
            if commits or corrections:
                fate = []
                if commits:
                    fate.append("вписал {}".format(commits))
                if corrections:
                    fate.append("поправили {}".format(corrections))
                text += " — " + ", ".join(fate)
            lines.append(text + ".")
        rest = len(kinds) - len(lines)
        if rest > 0:
            lines.append("…и ещё {}.".format(rest))
        for kind in kinds:
            if self.cooled(kind):
                lines.append(self._cool_line(kind))
        return lines

    def _bump(self, kind: str, counter: str) -> None:
        """Растит счётчик вида на единицу; файл — лениво (этап 143).

        Счётчик сразу в ОЗУ (count честен с той же секунды), запись
        файла копится: раз в FLUSH_EVERY событий. Прежде каждое
        событие писало файл целиком — две записи на каждый ответ
        (note_answer растит вид и уверенность), пока профилировщик
        по собственной карте часов не нашёл это узким местом
        (этап 143, петля R20 — оборот «находка → правка»).
        """
        bucket = self._items.setdefault(kind, {})
        bucket[counter] = bucket.get(counter, 0) + 1
        self._pending += 1
        if self._pending >= FLUSH_EVERY:
            self.flush()

    def flush(self) -> None:
        """Пишет накопленные события в файл (если он есть и есть что).

        Ленивое сохранение (этап 143): _bump копит, flush пишет —
        те же часы, что у slowmap. Вызывается при прощании (main.run)
        и потолком FLUSH_EVERY внутри _bump: короткая встреча
        переживает перезапуск, а записи файла падают с двух на каждый
        ответ до одной на 32 ответа. Неудачное сохранение не роняет
        программу: счётчики остаются в ОЗУ.
        """
        if self._path is None or self._pending == 0:
            return
        files.write_text(
            self._path,
            json.dumps(self._items, ensure_ascii=False, indent=2,
                       sort_keys=True))
        self._pending = 0

    @staticmethod
    def _parse(raw: Optional[str]) -> Dict[str, Dict[str, int]]:
        """Текст файла -> статистика: только {вид: {счётчик: число}}.

        Чужой формат (список, строки, отрицательные числа, битый JSON)
        молча отбрасывается — потеря статистики не роняет программу.
        """
        if raw is None:
            return {}
        try:
            data = json.loads(raw)
        except ValueError:  # битый JSON
            return {}
        if not isinstance(data, dict):
            return {}
        items: Dict[str, Dict[str, int]] = {}
        for kind, counters in data.items():
            if len(items) >= MAX_KINDS:
                break
            if not isinstance(kind, str) or not isinstance(counters, dict):
                continue
            clean: Dict[str, int] = {}
            for counter, value in counters.items():
                if (isinstance(counter, str) and counter
                        and isinstance(value, int) and not isinstance(value, bool)
                        and value > 0):
                    clean[counter] = value
            if clean:
                items[kind] = clean
        return items
