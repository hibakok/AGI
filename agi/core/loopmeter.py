# -*- coding: utf-8 -*-
"""Мера петли: журнал оборотов живых петель самоулучшения (этап 139, R20 — шаг 1).

Ступень R20 «Рекурсивное самоулучшение» (docs/Лестница AGI.md, этаж 7
«Сингулярность»): петля, в которой каждое самоулучшение ускоряет
следующее. Прямой тест сингулярности невозможен сегодня честно —
лестница требует ИЗМЕРИМЫХ ПРОКСИ: «оборотов на встречу и время
„находка → правка“» (Глобальные планы, уровень 5). До этапа у петель
не было числа: обороты самоправки кода (R19) доказаны замерами этапов
(fuzz-стресс «до/после»), а ЖИВЫЕ петли — те, что замыкаются в самом
диалоге без всяких сессий разработки, — не считал никто. Этот модуль
даёт петле ЧИСЛО: каждый замкнутый оборот пишется записью с меткой
встречи, видом и возрастом, переживает перезапуск (data/loopmeter.json)
и показывается вопросом «как быстро ты самоулучшаешься» и строкой
в «статусе» — рост становится видим как тренд (прецедент: perftrend
для запуска, slowmap для ветвей ответа).

Какие петли меряются (живые, все уже работают в программе):

- ЗНАНИЕ: слепая зона (пробел найден) закрылась знанием — из разговора,
  из файла опыта, гигиеной при старте (единая точка замыкания —
  remind.close_answered_list, все источники в ней). Оборот пишет
  число закрытых зон; возраст не пишется честно: время рождения зоны
  память не хранит — выдумывать его было бы суррогатом.
- ЦЕЛЬ: собственная цель (пробел со спросом стал обязательством,
  этап 98) закрылась знанием (owngoals.close_learned). Возраст —
  от постановки (owngoals.set_goal, новая цель) до закрытия,
  календарем: постановка и закрытие часто живут в разных встречах,
  собственные часы процесса тут не годятся. Слова открытых целей
  хранит своя секция файла — это журнал времени рождения, не вторая
  правда о целях (как slowmap — производная наблюдения).
- СПОСОБНОСТЬ: просьба способности накопила спрос (cantdo.note,
  этап 122), и кирпичик написан и принят самой (sandbox.make, fresh,
  этап 123; из знания — countlearn, этап 130). Возраст — от первого
  спроса до принятия, моими часами (time.monotonic): спрос и принятие
  живут в одном живом диалоге. Спрос старого процесса честно не
  переживает перезапуск — такой оборот пишется без возраста, а не
  с выдуманным.

Чего мера честно НЕ считает: обороты самоправки кода R19 — они
замыкаются в сессиях разработки над репозиторием, не в живом диалоге,
и уже измерены замерами этапов (fuzz/perftrend); приписывать их живой
встрече было бы выдумкой. Мера петли — прокси R20 по определению
лестницы: рост числа и падение возраста оборотов от встречи к встрече
и есть «следующее самоулучшение нашлось быстрее», ставшее числом.

Правила честности (как у всех журналов проекта):

- пустой журнал молчит: ни строки в «статусе», ни чисел в ответе —
  честное «петля ещё не замыкалась» с путём, как замер начинается;
- возраст пишется только известный (> 0): нуля не бывает, неизвестное
  не выдумывается — запись просто короче;
- чужой файл (битый JSON, списки вместо записей, отрицательные
  числа) молча отбрасывается: потеря журнала не роняет программу,
  худшее, что случится, мера начнётся заново;
- потолки MAX_TURNS (обороты) и MAX_GOALS_OPEN (открытые цели):
  память не зависит от величины чужого файла, старые обороты уходят
  первыми;
- запись ленивая по событию: оборот замкнулся — запись сразу (события
  редки, на каждый оборот не шумит); спрос способностей копится
  в ОЗУ (каждая просьба — не событие файла).

Формат файла data/loopmeter.json — три секции:

    {"цели": {"коралл": 1765000000.0},
     "зоны": 5,
     "обороты": [["06.12.2026 12:30:05", "способность", "гласные", 45.0]]}

«цели» — epoch постановки открытых целей (для возраста при закрытии),
«зоны» — общий счётчик закрытых слепых зон (событие закрытия одно,
а зон в нём бывает несколько — сводка честна числом зон), «обороты» —
записи [метка встречи, вид, предмет, возраст_сек]; возраст —
необязательное четвёртое поле, только известный.

Модуль — одна тема «мера петли» тремя кирпичиками (по прецеденту
slowmap): журнал (LoopMeter — данные), хуки замыкания (zones_closed,
goal_opened/goals_closed, demand/spun_skill — зовут точки петель)
и вопрос о себе (reply — ветвь мышления, маршрутизируется selfask
после отчёта о правке: замер, правка и мера — одна семья R19–R20).
Знает system/files, system/info (метка встречи), text и слова-
заполнители вопросов о себе (bio.LEAD_WORDS); ни про консоль, ни
про хранение выше своего файла модуль не знает.
"""
from __future__ import annotations

import json
import time
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import text
from .bio import LEAD_WORDS

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .state import AppState

# Сколько оборотов помнить: журнал роста петли важен, но память
# не растёт бесконечно — уходят самые старые (как события летописи).
MAX_TURNS = 500

# Сколько открытых целей держать для возраста: цели редки, потолок
# защищает память от чужого файла.
MAX_GOALS_OPEN = 20

# Сколько оборотов показывать в ответе: длинные списки утомляют,
# остальное честно признаётся числом.
SHOWN_TURNS = 5

# Виды живых петель (одни слова на запись, показ и «статус»).
KIND_ZONE = "знание"
KIND_GOAL = "цель"
KIND_SKILL = "способность"

# Обороты вопроса о скорости своей петли: «как быстро ты
# самоулучшаешься» — вопрос О СЕБЕ, как «что у тебя медленно»
# (slowmap) и «что ты изменила в себе» (factindex) — без ключевых
# слов, без команд. Обороты длинные и точные — случайная фраза
# вопросом не становится.
LOOP_PREFIXES = (
    "как быстро ты самоулучшаешься",
    "как быстро ты улучшаешь себя",
    "как быстро ты самоулучшаешь",
    "с какой скоростью ты самоулучшаешься",
    "какая у тебя скорость самоулучшения",
    "как быстро работает твоя петля",
    "какая у тебя скорость роста",
    "как быстро ты растёшь",
)

# Слова после оборота, которые не меняют смысл вопроса (как REST_WORDS
# у своего замера). Что-то другое в остатке — фраза не о скорости
# петли, честный отказ.
REST_WORDS = ("сейчас", "сегодня", "вообще", "пока", "точно", "ещё",
              "еще", "тут", "здесь", "на самом деле")


def _normalize_lead(phrase: str) -> str:
    """Нормализованная фраза без слов-заполнителей в начале.

    Кирпичик-связка (как у slowmap и factindex): «а как быстро ты
    самоулучшаешься» и «как быстро ты самоулучшаешься» — один вопрос;
    заполнители — общие с вопросами о себе (одно правило bio.LEAD_WORDS).
    """
    return text.strip_lead(text.normalize(phrase), LEAD_WORDS)


def asking(phrase: str) -> bool:
    """Вопрос о скорости своей петли: True / False.

    False — фраза не вопрос о петле (мышление идёт дальше по порядку).
    Оборот узнаётся в начале фразы, хвост — только слова-указатели:
    «как быстро ты самоулучшаешься на той неделе» — не о петле
    (честный отказ, не угадывание).
    """
    normalized = _normalize_lead(phrase)
    if not normalized:
        return False
    for prefix in LOOP_PREFIXES:
        if not normalized.startswith(prefix):
            continue
        rest = normalized[len(prefix):].strip()
        if not rest or all(word in REST_WORDS for word in rest.split()):
            return True
        return False
    return False


def _age_text(seconds: float) -> str:
    """Возраст петли в читаемом виде: «<1 с», «45 с», «12 мин», «3 ч».

    Кирпичик честного показа (прецедент — slowmap._spent_text): возраст
    живёт в секундах, показ — человеком. Возраст цели бывает днями
    (календарь между встречами) — единицы растут честно; дробная
    секунда честно зовётся «<1 с», а не «0 с»: нуля не бывает,
    петля работала.
    """
    if seconds < 1:
        return "<1 с"
    if seconds < 60:
        return "{} с".format(int(round(seconds)))
    if seconds < 3600:
        return "{} мин".format(int(round(seconds / 60)))
    if seconds < 86400:
        return "{} ч".format(int(round(seconds / 3600)))
    return "{} дней".format(int(round(seconds / 86400)))


class LoopMeter:
    """Журнал оборотов живых петель самоулучшения: записи и возрасты."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — журнал только в ОЗУ (так работают проверки);
        иначе — долговременный: грузится при старте, сохраняется
        на каждом обороте (события редки — запись по событию честна).
        Метка встречи — своя на запуск (info.now_string, как у летописи
        роста): обороты одной встречи остаются рядом и в файле.
        """
        from ..system import info

        self._path = path
        self._meet = info.now_string()
        self._turns: List[List] = []
        self._goal_marks: Dict[str, float] = {}
        self._zones_total = 0
        self._demands: Dict[str, float] = {}  # спрос способностей, ОЗУ
        if self._path is not None:
            self._parse_into(files.read_text(self._path))

    # -- хуки замыкания: зовут сами точки петель -------------------

    def zones_closed(self, count: int) -> None:
        """Оборот петли ЗНАНИЯ: слепые зоны закрылись (сколько).

        Единая точка — remind.close_answered_list (все источники
        знания): разговор, файл опыта, команда памяти, гигиена при
        старте. Возраст не пишется честно: время рождения зоны память
        не хранит. Событие закрытия одно, зон в нём бывает несколько —
        общий счётчик зон честнее числа событий в сводке. Ноль —
        не оборот (закрывать было нечего).
        """
        if count <= 0:
            return
        from .passage import plural

        self._zones_total += count
        self._spun(KIND_ZONE,
                   "{} {}".format(count, plural(count, "зона", "зоны",
                                                "зон")))

    def goal_opened(self, word: str) -> None:
        """Петля ЦЕЛИ началась: пробел со спросом стал целью (этап 98).

        Запоминается epoch постановки (секунды календаря): цель может
        закрыться в другой встрече — возраст считается через перезапуски.
        Вызывает owngoals.set_goal на НОВОЙ цели; потолок MAX_GOALS_OPEN
        уносит самые старые метки. Слово нормализуется как ключ фактов.
        """
        key = text.normalize(word)
        if not key:
            return
        self._goal_marks[key] = time.time()
        while len(self._goal_marks) > MAX_GOALS_OPEN:
            oldest = min(self._goal_marks, key=self._goal_marks.get)
            del self._goal_marks[oldest]
        self._save()

    def goals_closed(self, words: List[str]) -> None:
        """Обороты петель ЦЕЛИ: цели закрылись знанием.

        Для каждого закрытого слова пишется оборот с возрастом от
        постановки (goal_opened): календарём, честно через перезапуски.
        Метки постановки не было (цель из чужого файла, потолок унёс) —
        оборот без возраста, а не с выдуманным. Вызывает
        owngoals.close_learned — одна точка на все источники закрытия.
        """
        for word in words:
            key = text.normalize(word)
            mark = self._goal_marks.pop(key, None)
            age = time.time() - mark if mark is not None else 0.0
            self._spun(KIND_GOAL, key, age)
        if words:
            self._save()

    def demand(self, subject: str) -> None:
        """Петля СПОСОБНОСТИ началась: просьба накопила спрос (этап 122).

        Запоминается время спроса моими часами (time.monotonic):
        спрос и принятие живут в одном живом диалоге. ОЗУ, не файл:
        каждая просьба — не событие файла, спрос старого процесса
        честно не переживает перезапуск. Знакомый предмет — время
        обновляется: честнее считать от последней просьбы, чем от
        забытой первой.
        """
        key = text.normalize(subject)
        if key:
            self._demands[key] = time.monotonic()

    def spun_skill(self, subject: str, aliases: Tuple[str, ...]) -> None:
        """Оборот петли СПОСОБНОСТИ: кирпичик написан и принят (fresh).

        Возраст — от первого известного спроса предмета и его псевдонимов
        до принятия, моими часами; спрос старого процесса не пережил —
        оборот без возраста. Спрос принадлежит способности и тогда,
        когда ключ спроса НАЧИНАЕТСЯ с её имени: просьба копится хвостом
        («посчитай гласные в слове мир» -> «гласные в слове мир»),
        а чертёж из знания называется носителем — первым словом хвоста
        («гласные», countlearn, этап 130); врождённые чертежи совпадают
        точно («римские числа»). Записывают sandbox.make (fresh и state)
        — единая точка всех принятий.
        """
        names = {text.normalize(one) for one in (subject,) + aliases
                 if text.normalize(one)}
        marks = []
        for key in list(self._demands):
            if key in names or any(key.startswith(name + " ")
                                   for name in names):
                marks.append(self._demands.pop(key))
        age = time.monotonic() - min(marks) if marks else 0.0
        self._spun(KIND_SKILL, subject, age)

    # -- показ -----------------------------------------------------

    def count(self) -> int:
        """Сколько оборотов в журнале (0 — петля не замыкалась)."""
        return len(self._turns)

    def count_kind(self, kind: str) -> int:
        """Сколько оборотов вида: «знание», «цель», «способность»."""
        return sum(1 for one in self._turns if one[1] == kind)

    def zones_total(self) -> int:
        """Сколько слепых зон закрыли обороты знания (общий счётчик).

        Событие закрытия одно, зон в нём бывает несколько («Новое
        знание закрыло 2 слепые зоны» — оборот один, честный счёт —
        две зоны).
        """
        return self._zones_total

    def meets(self) -> List[str]:
        """Метки встреч с оборотами (по порядку появления, без повторов).

        Встреча — единица меры, как у летописи роста: «оборотов
        на встречу» считается по меткам. Порядок встречаемости
        устойчив (журнал растёт в конец).
        """
        order: List[str] = []
        for meet, _kind, _subject, _age in self._turns:
            if meet not in order:
                order.append(meet)
        return order

    def turns(self) -> List[Tuple[str, str, str, float]]:
        """Все обороты копией: (метка, вид, предмет, возраст_сек)."""
        return [(one[0], one[1], one[2], one[3]) for one in self._turns]

    def average_age(self) -> Optional[float]:
        """Средний возраст замкнутых петель со временем: сек / None.

        Считаются только обороты с известным возрастом (знание честно
        не в счёт: возраст зон не хранится). Нет ни одного — None:
        среднего не бывает, выдумывать ноль нечестно.
        """
        ages = [one[3] for one in self._turns if one[3] > 0]
        if not ages:
            return None
        return sum(ages) / len(ages)

    def lines(self) -> List[str]:
        """Строка оборотов для «статуса»: [] — журнал пуст.

        «— оборотов петли самоулучшения: 3 (знание: 5 зон, цели: 1,
        способности: 1)» — мера петли R20 рядом со своим замером
        (slowmap) и статистикой методов: одна семья строк роста.
        """
        from .passage import plural

        if not self._turns:
            return []
        zones = self.zones_total()
        goals = self.count_kind(KIND_GOAL)
        skills = self.count_kind(KIND_SKILL)
        parts = []
        if zones:
            parts.append("знание: {} {}".format(
                zones, plural(zones, "зона", "зоны", "зон")))
        if goals:
            parts.append("цели: {}".format(goals))
        if skills:
            parts.append("способности: {}".format(skills))
        share = ", ".join(parts) if parts else "возрастов пока нет"
        return ["— оборотов петли самоулучшения: {} ({})".format(
            len(self._turns), share)]

    # -- журнал ----------------------------------------------------

    def _spun(self, kind: str, subject: str, age: float = 0.0) -> None:
        """Пишет оборот: [метка встречи, вид, предмет, возраст].

        Возраст — только известный (> 0): нуля не бывает, неизвестное
        не выдумывается. Потолок MAX_TURNS уносит самые старые обороты.
        Сохранение — здесь же (запись по событию: обороты редки).
        """
        self._turns.append([self._meet, kind, " ".join(subject.split()),
                            float(age) if age > 0 else 0.0])
        del self._turns[:-MAX_TURNS]
        self._save()

    def _save(self) -> None:
        """Сохраняет журнал в файл, если он долговременный.

        Неудачное сохранение не роняет программу: обороты остаются
        в ОЗУ (как карта часов).
        """
        if self._path is None:
            return
        data = {"цели": self._goal_marks,
                "зоны": self._zones_total,
                "обороты": [one if one[3] > 0 else one[:3]
                            for one in self._turns]}
        files.write_text(
            self._path,
            json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))

    def _parse_into(self, raw) -> None:
        """Текст файла -> журнал: только честные записи.

        Чужой формат (не словарь, битый JSON, записи не того вида,
        отрицательные возрасты) молча отбрасывается — потеря журнала
        не роняет программу, мера начнётся заново. Потолки защищают
        память от чужого файла.
        """
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:  # битый JSON
            return
        if not isinstance(data, dict):
            return
        marks = data.get("цели")
        if isinstance(marks, dict):
            for word, mark in marks.items():
                if (isinstance(word, str) and word.strip()
                        and _epoch(mark) and len(self._goal_marks) < MAX_GOALS_OPEN):
                    self._goal_marks[word] = mark
        zones = data.get("зоны")
        if isinstance(zones, int) and not isinstance(zones, bool) \
                and zones > 0:
            self._zones_total = zones
        turns = data.get("обороты")
        if isinstance(turns, list):
            for one in turns:
                if not isinstance(one, list) or len(one) < 3:
                    continue
                meet, kind, subject = one[0], one[1], one[2]
                if not all(part is not None and str(part).strip()
                           for part in (meet, kind, subject)):
                    continue
                age = one[3] if len(one) > 3 and _seconds(one[3]) else 0.0
                self._turns.append([str(meet), str(kind), str(subject),
                                    age])
            del self._turns[:-MAX_TURNS]


def _epoch(value) -> bool:
    """Число для epoch времени: float > 0 (bool — не число)."""
    return (isinstance(value, float) and not isinstance(value, bool)
            and value > 0)


def _seconds(value) -> bool:
    """Число для возраста петли: float > 0 (bool — не число)."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and value > 0)


def reply(phrase: str,
          state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ на вопрос о скорости своей петли: (текст, причина, у) / None.

    Числа — дословные записи собственного журнала (сколько оборотов,
    каких видов, за сколько встреч, возраст известных), уверенность
    «уверен»: это показание собственных данных, не вывод. Журнал пуст —
    честное «петля ещё не замыкалась» с путём, как обороты начинаются
    (любая реплика, без команд). None — фраза не вопрос о петле:
    мышление идёт дальше по порядку.
    """
    from .passage import plural

    if not asking(phrase):
        return None
    meter = state.loopmeter
    if not meter.count():
        return ("Моя петля самоулучшения ещё не замкнулась ни разу — "
                "числа пока нет. Я считаю живые обороты: пробел знания "
                "закрылся знанием, моя цель (спрос дважды — цель до "
                "закрытия), новая способность (спрос — кирпичик принят). "
                "Скажите любой факт, попросите способность — оборот "
                "запишется сам, без команд, и этот вопрос покажет "
                "скорость.",
                "вопрос о себе (мера петли пуста)", "уверен")
    turns = meter.turns()
    meets = meter.meets()
    zones = meter.zones_total()
    goals = meter.count_kind(KIND_GOAL)
    skills = meter.count_kind(KIND_SKILL)
    lines = ["Моя петля самоулучшения замкнулась {} {} за {} {}.".format(
        len(turns), plural(len(turns), "оборот", "оборота", "оборотов"),
        len(meets), plural(len(meets), "встречу", "встречи", "встреч"))]
    parts = []
    if zones:
        parts.append("знание закрыло {} {}".format(
            zones, plural(zones, "зону", "зоны", "зон")))
    if goals:
        parts.append("целей закрыто {}".format(goals))
    if skills:
        parts.append("способностей написано {}".format(skills))
    if parts:
        lines.append("Из них: " + ", ".join(parts) + ".")
    lines.append("Последние обороты:")
    for meet, kind, subject, age in turns[-SHOWN_TURNS:]:
        line = "— {}: {} — {}".format(meet, kind, subject)
        if age > 0:
            line += " — от находки до правки {}".format(_age_text(age))
        lines.append(line)
    rest = len(turns) - SHOWN_TURNS
    if rest > 0:
        lines.append("…и ещё {}.".format(rest))
    average = meter.average_age()
    if average is not None:
        lines.append(
            "Средний путь от находки до правки (где возраст известен): "
            "{}.".format(_age_text(average)))
    return ("\n".join(lines), "вопрос о себе (мера петли)", "уверен")
