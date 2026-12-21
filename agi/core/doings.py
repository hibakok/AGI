# -*- coding: utf-8 -*-
"""ФОРМЫ ВОПРОСА ДЕЙСТВИЯ ИЗ ОПЫТА: «чем занята щука» (ЭТАП 360).

Столп «Самоулучшение структуры» (фронт 2 ревизии 154 разбора —
«формы вопросов из опыта», прецедент 245). Живая проба ДО кода —
tools/probe360_before.py (сцены А–Б). ПО КОДУ (не по документации):
вопрос действия (этап 353) знает ОДНУ врождённую форму — DOING_WORD
«делает» (actionhear:160): вопросное «что» + глагол «делает»,
обе метки врождённые. Живая речь о действиях богаче: «чем занята
щука», «чем занимается оса» — глагол-связка вопроса НЕ «делает»,
а ДОРОГА ответа та же (скан фактов-действий предмета). До этапа
такой вопрос падал в запасной отказ при живом факте — прямое
попрание требования 3 цели (никаких ключевых слов: формы обязаны
расти из опыта).

ПОЧЕМУ НЕ askforms (прецедент 245 «по профессии»): оборот 245 —
КУСОК из 2–3 слов между покрытыми (TURN_MIN..TURN_MAX) — рождается
парами ВОПРОС+ВОПРОС и вопрос+урок через непокрытый кусок. Связка
вопроса действия — ОДНО слово-глагол («занята», «занимается»),
одесловный кусок TURN_MIN не пропускает вовсе, а пара «вопрос
оборота + урок действия» несёт другую геометрию: урок покрывает
СУБЪЕКТ и ГЛАГОЛ-ДЕЙСТВИЕ, а слова вопроса между вопросным словом
и предметом — СВЯЗКА формы. Механизм ближе к маркерам (этап 66):
улика копится повтором и подтверждается уроком.

МЕХАНИЗМ (та же честность, что у всех научений из опыта):

- ВОПРОС ФОРМЫ: фраза с ВОПРОСНЫМ словом (врождённый словарь)
  и ПРЕДМЕТОМ вокруг, у предмета есть знание (факт-действие
  или кандидат); слова вопроса БЕЗ вопросного и предмета —
  КАНДИДАТЫ связки (обычно одно слово между ними);
- пара «вопрос + урок»: урок — действие того же предмета
  (actionhear.action_sides) — связка-кандидат урока НЕ покрывает
  (урок несёт СВОЙ глагол действия: «охотится» не «занята»):
  непокрытые слова вопроса при покрытии предметом — связка;
- ОДИН свидетель — случайность: первый кандидат хранится и ждёт
  второго (ДРУГОГО предмета — повтор того же предмета не улика,
  как у маркеров); второй — рождение, связка выучена;
- выученная связка работает КАК врождённое «делает»: вопрос
  «чем занята X» отвечает сканом фактов-действий предмета
  (doing_answer той же дорогой);
- детерминизм: перебор — порядок прихода; потолки числами
  (MAX_DOINGS) — склад — леса научения, не память.

Файл data/doings.json: {"pairs": {связка: [предмет, вопрос]},
"learned": {связка: счёт}} — формат прецедента turns.json.
path=None — только ОЗУ (проверки; договор частей состояния).

Кирпичики модуля (по методике: вход, выход, функция):

- Doings — склад: кандидаты и выученные связки;
- note_pair(вопрос, предмет, урок) -> первая пара / None — улика
  пары; второй свидетель — рождение (возврат первой пары);
- learn(связка, пример) — выучить связку (счёт растёт);
- asking(фраза) -> (предмет, связка) / None — узнать вопрос
  формы: фраза несёт выученную связку и вопросное слово;
- asking_gates(фраза, состояние) -> связка / None — форма ли
  фраза выученного вопроса действия (одна точка правды для
  doing_answer и question-side потребителя);
- words(связка) -> [слово] — слова связки (для среза из головы).

Модуль — помощник понимания (как askforms): знает текст и морфологию;
ни про консоль, ни про память не знает ничего. Потребители —
actionhear.doing_answer (распознавание формы) и урок действий
(дорога урока зоны: пара «вопрос + урок» замечается в tailask —
вопрос формы уже звучал, урок действия пришёл).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import text

# Максимум кандидатов и связок: леса научения, не память (прецедент
# MAX_TURNS/MAX_PAIRS у askforms — старшие вытесняются).
MAX_DOINGS = 100

# Максимум слов выученной связки: живые связки вопроса действия
# коротки («занята», «занимается» — одно; «чем занята» срезается
# вопросным словом); длиннее трёх — не форма, а объект вопроса.
DOING_MAX = 3


def _words(phrase: str) -> List[str]:
    """Нормализованные слова фразы (общая валюта text.normalize)."""
    return text.normalize(phrase).split()


def near_pair(question: str, subject: str,
              lesson: str) -> Optional[Tuple[str, ...]]:
    """Непокрытые слова вопроса — кандидат связки: кортеж / None.

    Вопрос формы: вопросное слово (врождённый словарь) + предмет
    (группа или одиночный) + прочие слова. Урок — действие того
    же предмета (actionhear.action_sides живёт у потребителя):
    покрытие вопроса — СУБЪЕКТ урока корнем; слова вопроса,
    НЕ покрытые уроком (по корням) и НЕ вопросные — СВЯЗКА-кандидат
    (непрерывный кусок от вопросного слова до предмета). Пусто
    или длиннее DOING_MAX — None (не форма). Врождённое «делает»
    кандидатом не живёт: форма действия уже знает это слово —
    учить врождённое = копить мусор. Чистый предикат.
    """
    from . import actionhear, morph, roleparse  # лениво: словари

    words = _words(question)
    if not any(word in roleparse.QUESTION_WORDS for word in words):
        return None
    lesson_words = _words(lesson)
    stems = {morph.stem(word) for word in lesson_words}
    stems |= {morph.base(word) for word in lesson_words}
    piece = [word for word in words
             if word not in roleparse.QUESTION_WORDS
             and word != actionhear.DOING_WORD
             and morph.stem(word) not in stems
             and morph.base(word) not in stems]
    if not piece or len(piece) > DOING_MAX:
        return None
    # Связка — СЛОВА ФОРМЫ: без предмета урока (он покрыт) и без
    # вопросных слов (врождённые). Остаток и есть кандидат.
    return tuple(piece)


class Doings:
    """Склад выученных связок вопроса действия: data/doings.json.

    Кандидат — (предмет, вопрос): связка-слово из вопроса не
    покрыта уроком того же предмета; ждёт второго свидетеля
    ДРУГОГО предмета. Выученная связка — работает как врождённое
    «делает» (asking узнаёт форму). path=None — только ОЗУ
    (проверки; тот же договор, что у всех частей состояния).
    """

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — склад только в ОЗУ; иначе — долговременный."""
        self._path = path
        self._pairs: Dict[str, List[str]] = {}
        self._learned: Dict[str, int] = {}
        # Имя связки — слово первой встречи (ключ — корни):
        # «занята» и «занят» — одна связка, звучит как сказала
        # первая пара.
        self._learned_names: Dict[str, str] = {}
        if self._path is not None:
            self._load()

    def _load(self) -> None:
        """Чтение файла склада: тихая ошибка = пустой склад."""
        raw = files.read_text(self._path)
        if not raw:
            return
        try:
            data = json.loads(raw)
        except ValueError:
            return
        if not isinstance(data, dict):
            return
        pairs = data.get("pairs")
        if isinstance(pairs, dict):
            for key, value in pairs.items():
                if (isinstance(key, str) and isinstance(value, list)
                        and len(value) == 2
                        and all(isinstance(one, str) for one in value)):
                    self._pairs[key] = list(value)
        learned = data.get("learned")
        if isinstance(learned, dict):
            for key, value in learned.items():
                if isinstance(key, str) and isinstance(value, int) \
                        and not isinstance(value, bool) and value >= 1:
                    self._learned[key] = value
        names = data.get("names")
        if isinstance(names, dict):
            for key, value in names.items():
                if isinstance(key, str) and isinstance(value, str):
                    self._learned_names[key] = value

    def _save(self) -> None:
        """Сохранение склада; тихая ошибка не роняет научение."""
        if self._path is None:
            return
        files.write_text(
            self._path,
            json.dumps({"pairs": self._pairs, "learned": self._learned,
                        "names": self._learned_names},
                       ensure_ascii=False, sort_keys=True))

    def _root_key(self, piece: Tuple[str, ...]) -> str:
        """Ключ связки по КОРНЯМ слов: «занята»/«занят» — один ключ.

        Живая речь склоняет связку («чем занята оса» / «чем занят
        кот» — одна форма): сведение по корню (морф.stem) рождает
        связку с обеих сторон; запоминается СЛОВО первой встречи
        (хранить корень — терять произношение).
        """
        from . import morph  # лениво: корни — общая валюта

        return " ".join(morph.stem(word) for word in piece)

    def note_pair(self, piece: Tuple[str, ...], subject: str,
                  question: str) -> Optional[Tuple[str, str]]:
        """Улика пары: (предмет, вопрос) с непокрытым куском.

        Возврат — ПЕРВАЯ пара (предмет, вопрос), если эта улика —
        ВТОРОЙ свидетель (кусок уже ждал от ДРУГОГО предмета):
        рождение, пара уходит из склада. Повтор того же предмета —
        не свидетель (одна фраза — не закономерность). None —
        первый свидетель (пара сохранена и ждёт) или связка
        уже выучена (пары не копим). Ключ куска — КОРНИ слов
        (форма «занята»/«занят» — одна связка, сведение по корню,
        как вся живая валюта морфологии).
        """
        key = self._root_key(piece)
        if key in self._learned or key in self._pairs \
                and self._pairs[key][0] == subject:
            return None
        stored = self._pairs.get(key)
        if stored is None:
            if len(self._pairs) >= MAX_DOINGS:
                oldest = next(iter(self._pairs))
                del self._pairs[oldest]
            self._pairs[key] = [subject, text.normalize(question)]
            self._save()
            return None
        first = (stored[0], stored[1])
        del self._pairs[key]
        return first

    def learn(self, piece: Tuple[str, ...]) -> None:
        """Выучить связку: рождение = вторая пара другого предмета.

        Счёт растёт с каждого нового вопроса этой формы (связки
        крепнут от употребления, как обороты от разборов). Ключ —
        КОРНИ слов («занята»/«занят» — одна связка), имя для
        распознавания — СЛОВО первой встречи (рождается той парой,
        что закрыла рождение).
        """
        key = self._root_key(piece)
        if key not in self._learned_names:
            if len(self._learned) >= MAX_DOINGS:
                oldest = next(iter(self._learned))
                del self._learned[oldest]
                self._learned_names.pop(oldest, None)
            self._learned[key] = 0
            self._learned_names[key] = " ".join(piece)
        self._learned[key] = int(self._learned[key]) + 1
        self._save()

    def list_doings(self) -> List[Tuple[str, ...]]:
        """Выученные связки списками слов (алфавит — детерминизм).

        Слова — имена первой встречи (ключи корни): «занята»
        звучит и для «чем занят кот» — одна связка.
        """
        return sorted(tuple(self._learned_names.get(key, key).split())
                      for key in self._learned)

    def asking(self, phrase: str,
               subject: str) -> Optional[Tuple[str, str]]:
        """Вопрос несёт выученную связку: (связка, предмет) / None.

        Фраза — вопрос формы действия, когда в ней есть вопросное
        слово (врождённый словарь), предмет (передан потребителем:
        слова вокруг связки) и сама связка (непрерывный кусок слов
        фразы). Порядок слов живой речи свободен: связка ищется
        в любом месте. None — выученной связки в фразе нет.
        """
        words = _words(phrase)
        for doing in self.list_doings():
            size = len(doing)
            if size >= len(words):
                continue
            for start in range(len(words) - size + 1):
                if tuple(words[start:start + size]) != doing:
                    continue
                if subject and not any(
                        word == subject.split()[-1]
                        for word in words):
                    continue  # предмет обязан быть во фразе
                return " ".join(doing), subject
        return None

    def has_doing(self, words: List[str]) -> bool:
        """Правда ли, что слова несут выученную связку действия.

        Чистый предикат (одна точка правды для распознавания формы):
        непрерывный кусок слов совпадает с выученной связкой ПО
        КОРНЯМ («чем занят кот» несёт связку «занята»: корень
        один — живая речь склоняет связку, понимание не теряет
        форму от склонения).
        """
        from . import morph  # лениво: корни — общая валюта

        roots = [morph.stem(word) for word in words]
        for doing in self.list_doings():
            size = len(doing)
            if size >= len(words):
                continue
            piece = [morph.stem(word) for word in doing]
            for start in range(len(roots) - size + 1):
                if roots[start:start + size] == piece:
                    return True
        return False

    def count_doings(self) -> int:
        """Сколько связок выучено (для «статуса» и проверок)."""
        return len(self._learned)

    def count_pairs(self) -> int:
        """Сколько пар ждёт второго свидетеля (для «статуса»)."""
        return len(self._pairs)


def root_stems(store) -> frozenset:
    """Корни слов всех выученных связок склада: frozenset.

    Связка живёт КОРНЯМИ («занята»/«занят» — одна связка):
    потребители срезают её из фразы по корню, не по слову
    (живая речь склоняет форму). Пустой склад — пустое множество.
    """
    from . import morph  # лениво: корни — общая валюта

    roots = set()
    for doing in store.list_doings():
        for word in doing:
            roots.add(morph.stem(word))
    return frozenset(roots)


def born_pairs(lesson: str, state) -> str:
    """Реплика, преподавшая знание, замечает пары связок: строка / «».

    ОДНА точка на все дороги знания (прецедент урока догадок этапа 235
    — closing оборота): урок — фраза, преподавшая знание; зоны —
    вопросы без ответа, ждущие того же знания. Пара для СВЯЗКИ
    вопроса действия: зона несёт вопросное слово + предмет
    (группу), урок — действие предмета (actionhear.action_sides);
    непокрытые уроком слова зоны — СВЯЗКА-кандидат
    («чем занята щука» + «щука охотится на мелкую рыбу» ->
    «занята»). Первый кандидат ждёт второго (ДРУГОЙ предмет),
    второй — рождение: связка выучена, вопрос этой формы
    отвечает дорогой действия. Возврат — строка пометки рождения
    (честное «поняла сама по двум вашим парам»), «» — пара
    только запомнилась или рождения нет.
    """
    from . import actionhear, morph  # лениво: стороны и корни

    sides = actionhear.action_sides(lesson)
    if sides is None:
        return ""
    subject, _verb, _tail = sides
    born = ""
    for asked, _count in state.gaps.items():
        # ЗОНА — о том же предмете, что урок (находка живого теста:
        # без фильтра урок «оса ловит мошек» мерялся зоной кота
        # и копил мусорные пары): слова зоны покрывают предмет
        # урока по корню.
        zone_words = _words(asked)
        if not any(morph.stem(word) == morph.stem(subject.split()[-1])
                   or morph.base(word) == morph.stem(subject.split()[-1])
                   for word in zone_words):
            continue
        piece = near_pair(asked, subject, lesson)
        if piece is None:
            continue
        first = state.doings.note_pair(piece, subject, asked)
        if first is None:
            continue
        state.doings.learn(piece)
        born = ("Связку вопроса «{}» я поняла сама по двум вашим "
                "парам — вопрос «{}» и урок «{}», вопрос «{}» и "
                "урок «{}» — вывод, не факт; теперь я слышу эту "
                "форму вопроса без подсказок.".format(
                    " ".join(piece), first[1], first[1],
                    asked, text.normalize(lesson)))
        break
    return born
