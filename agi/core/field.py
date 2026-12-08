# -*- coding: utf-8 -*-
"""Ассоциативное поле: связи слов, выученные из всего опыта (этап 150).

Ревизия направления 07.12.2026 нашла главный разрыв с целью: знание
системы — символьные записи, сравниваемые точными строками и корнями,
и каждый вид опыта живёт в своём хранилище со своими правилами.
Единого пространства, где смысл слова — его связи из опыта, не было.
Ассоциативное поле — первый кирпич такого пространства: взвешенная
сеть совместной встречаемости понятий, выучиваемая из ВСЕГО опыта.

Почему поле единое для всех модальностей: с R6–R8 любой опыт
(текст, файлы, картинки, видео, звук, миры) сводится в общую книгу
фактов памяти (data/memory.json). Поле учится прямо из неё:
«москва = столица россии» связывает «москва» со «столица» и «россия»,
«кот3 = кот» (зрение) связывает увиденное имя класса со словом —
связи между модальствами рождаются сами, без новых правил на каждый
формат. Второй источник — живая речь: каждая реплика пользователя
связывает свои слова (употребление — тоже опыт, как у человека:
значение слова из того, рядом с чем оно встречалось).

Две части поля (прецедент — индекс фактов этапа 136: производная
над памятью, пересобираемая при изменении):

- часть ФАКТОВ — производная памяти: синхронизируется лениво
  (sync) только в момент вопроса к полю — обычный диалог её не
  трогает, и она ничего не стоит живому пути; в файл не пишется
  (пересобирается из памяти при первом вопросе);
- часть РЕЧИ — собственный опыт поля: наблюдение каждой реплики
  (observe_phrase из цикла диалога), переживает перезапуск
  (data/field.json).

Честные границы: веса — целые числа встреч (не выдуманные векторы);
понятия с потолком CONCEPT_CAP (поле не растёт бесконечно на среднем
ПК); незнакомое слово ищется по корню (morph.stem) — только когда
точного понятия нет; ответ поля всегда помечен «вывод, не факт»
(ассоциация — не знание, честность прежде похожести).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from ..system.files import PathLike
from . import morph, storage, text

# Служебные слова, не несущие смысла: их совместная встречаемость — шум
# («чем похожи москва и париж» связывает не «чем» с «москва», а слова
# по делу). Список свой: поле учится по-своему, чужие списки фильтров
# не переиспользуются (изоляция ветвей). Этап 151 (профили понятий
# увидели шум вопросной речи): дополнены слова-обращения и глаголы
# просьбы вокруг темы — «что ты знаешь про зуквуф» не должно связывать
# «зуквуф» ни с «ты», ни с «знаешь», ни с «про»: спрос о слове —
# не опыт его смысла.
FILLER = frozenset(
    "и во в на со с к ко у об о а но же за по из от до при для или "
    "то это чем что как бы ли не ни есть "
    "ты знаешь знаю про скажи расскажи покажи подскажи".split())

# Потолок слов одной реплики: поле учится на фразах, а не на абзацах
# (абзац — материал извлечения знаний, его время уже прошло).
PHRASE_WORD_CAP = 12

# Потолок понятий части речи: поле растёт из диалога годами — потолок
# держит память конечной на среднем ПК (правило методики, раздел 11).
CONCEPT_CAP = 8192

# Сколько ассоциатов показывать в одном ответе: человек просит похожесть,
# а не словарь — пять связей видны сразу и не превращают ответ в список.
TOP_LIMIT = 5


def _add(store: Dict[str, Dict[str, int]], pair: Tuple[str, str],
         delta: int) -> None:
    """Меняет вес пары понятий на delta (в обе стороны — поиск симметричен).

    Новое понятие при полном потолке не заводится: поле честно
    перестаёт учить новое, не выбрасывая старое (жертва потолком
    названа, а не спрятана). delta = -1 вычитает встречу (факт
    изменился — прежние пары снимаются, новые ставятся).
    """
    first, second = pair
    for one, other in ((first, second), (second, first)):
        if one not in store and len(store) >= CONCEPT_CAP:
            return
        row = store.setdefault(one, {})
        row[other] = row.get(other, 0) + delta
        if row[other] <= 0:
            del row[other]
            if not row:
                del store[one]


def _pairs(words: List[str]):
    """Все пары разных слов списка (порядок пар не важен — вес симметричен)."""
    for i, first in enumerate(words):
        for second in words[i + 1:]:
            if first != second:
                yield first, second


def _clean_words(phrase: str) -> List[str]:
    """Слова фразы для поля: нормализация, без служебных, с потолком."""
    words = [word for word in text.normalize(phrase).split()
             if word not in FILLER]
    return words[:PHRASE_WORD_CAP]


def _fact_words(key: str, value: str) -> List[str]:
    """Слова факта: слова ключа и значения вместе, повторы — один раз.

    Список в значении («города = москва париж берлин») даёт и связи
    членов списка между собой — соседи по списку действительно
    встретились в одном опыте. Повтор слова в записи (формат троек
    хранит «X это Y» ключом и Y ещё раз значением) — не двойная
    встреча: одна запись — одна встреча своих разных слов.
    """
    words = _clean_words(key) + _clean_words(value)
    seen = set()
    unique = []
    for word in words:
        if word not in seen:
            seen.add(word)
            unique.append(word)
    return unique[:PHRASE_WORD_CAP]


# Обороты вопроса к полю: живут здесь (а не в fieldmind), чтобы поле
# могло узнать собственный вопрос и не учиться ему — слова спроса
# («связано», «похожи») не должны связываться в опыте с предметами
# вопроса; сами обороты узнаёт fieldmind (ветвь мышления над полем).
COMMON_LEADS = ("чем похожи ", "что общего у ", "что общего между ")
LINK_LEADS = ("с чем связано ", "с чем ассоциируется ",
              "какие ассоциации у ", "ассоциации ")
PATH_LEADS = ("как связаны ", "что связывает ")

# Обороты кросс-модального поиска (этап 153, шаг 3 столпа: ветвь
# crossmodal ищет сущности всех модальностей связями поля). Живут
# здесь по той же причине: спрос о похожем — не опыт смысла, поле
# по обороту узнаёт чужой вопрос и не учится ему (слово «похожее»
# не должно связываться с предметами поиска); сама ветвь берёт
# обороты отсюда — один источник правды для обеих сторон.
SEARCH_LEADS = ("покажи похожее на ", "покажите похожее на ",
                "найди похожее на ", "найдите похожее на ")

# Потолок поиска пути: сколько понятий обходится при поиске связей
# (больше — честное «пути не нашлось», а не вечный перебор; назван числом).
SEARCH_CAP = 400

# Сколько шагов искать между двумя предметами: два-три слова между —
# уже путь; глубже связь тоньше шума (потолок честности, не вычислений).
MAX_HOPS = 3


def is_question(phrase: str) -> bool:
    """Правда ли, что фраза — вопрос к полю (обороты COMMON/LINK_LEADS).

    Один источник правды об оборотах: observe_phrase не учится своим
    собственным вопросам (спрос — не опыт, а его разбор), а мышление
    не делит вопрос о поле на составные части по «и» (прецедент этапа
    106: фраза целиком главнее догадки о составном вопросе). Обороты
    кросс-модального поиска (SEARCH_LEADS, этап 153) — тоже вопрос:
    слово «похожее» — спрос, не опыт смысла.
    """
    norm = text.normalize(phrase)
    for lead in COMMON_LEADS + LINK_LEADS + PATH_LEADS + SEARCH_LEADS:
        if norm.startswith(lead):
            return True
    return False


class Field:
    """Сеть взвешенных связей понятий: выучивается из опыта, отвечает связями."""

    def __init__(self, path: Optional[PathLike] = None):
        """path=None — поле только в ОЗУ (проверки); иначе — долговременное."""
        self._path = path
        # Часть речи: понятие -> {понятие: вес} — собственный опыт поля.
        self._speech: Dict[str, Dict[str, int]] = {}
        # Часть фактов: производная памяти (пересобирается при изменении).
        self._facts: Dict[str, Dict[str, int]] = {}
        # Внесённые факты: ключ -> значение (чтобы синхронизация была
        # инкрементальной: новый факт — новые пары, изменённый — старые
        # сняты и новые поставлены, забытый — сняты).
        self._done: Dict[str, str] = {}
        if self._path is not None:
            self._speech = storage.load_pairs(self._path)

    # ---- обучение ----

    def observe_phrase(self, phrase: str) -> None:
        """Учится на реплике: слова фразы встретились вместе (+1 паре).

        Зовётся живым циклом диалога на репликах, которые НЕ стали
        знанием (console/repl.turn после мышления: версия памяти
        не выросла): употребление слов — тоже опыт, из него растут
        связи, которых нет ни в одном факте. Реплика, ставшая фактом,
        учит поле этим фактом (sync) — одна встреча не считается
        дважды. Собственные вопросы поля («с чем связано …») не
        учатся: слова спроса — интерфейс поля, а не опыт. Поле
        долговременное — переживает перезапуск; ОЗУ-поле (проверки)
        просто копит.
        """
        if is_question(phrase):
            return
        words = _clean_words(phrase)
        for pair in _pairs(words):
            _add(self._speech, pair, 1)
        self._save()

    def sync(self, memory) -> None:
        """Вносит изменения памяти фактов в часть фактов (лениво).

        Вызывается только вопросами к полю (fieldmind): обычный диалог
        факт-частью не платит. Инкрементально: полный проход только
        по итогам сравнения с _done — новые факты дают новые пары,
        изменённые снимают старые пары и дают новые, забытые снимают
        свои. Порядок детерминирован (items() отсортирован по алфавиту)
        — одни и те же факты дают одно и то же поле.
        """
        current = dict(memory.items())
        for key in sorted(self._done):
            if key not in current:
                for pair in _pairs(_fact_words(key, self._done[key])):
                    _add(self._facts, pair, -1)
                del self._done[key]
        for key, value in current.items():
            if self._done.get(key) == value:
                continue
            if key in self._done:
                for pair in _pairs(_fact_words(key, self._done[key])):
                    _add(self._facts, pair, -1)
            for pair in _pairs(_fact_words(key, value)):
                _add(self._facts, pair, 1)
            self._done[key] = value

    # ---- ответы ----

    def _row(self, word: str) -> Dict[str, int]:
        """Строка связей слова из обеих частей поля (факт + речь)."""
        row: Dict[str, int] = {}
        for store in (self._facts, self._speech):
            for other, weight in store.get(word, {}).items():
                row[other] = row.get(other, 0) + weight
        return row

    def knows(self, word: str) -> bool:
        """Знает ли поле слово (точное понятие в любой части)."""
        return (word in self._facts) or (word in self._speech)

    def associates(self, word: str) -> List[Tuple[str, int]]:
        """Ассоциаты слова: [(слово, вес)] по убыванию веса, ties — алфавит.

        Незнакомое точное слово честно пробует корень: «москвы» найдёт
        «москва» (морфология — общий кирпичик мышления). Это запасной
        путь, а не основной: формы слов в поле тоже учатся сами.
        """
        if self.knows(word):
            row = self._row(word)
        else:
            row = {}
            root = morph.stem(word)
            for store in (self._facts, self._speech):
                for concept in store:
                    if morph.stem(concept) == root and concept != word:
                        for other, weight in store[concept].items():
                            row[other] = row.get(other, 0) + weight
        return sorted(row.items(), key=lambda item: (-item[1], item[0]))

    def profile(self, words: List[str]) -> Dict[str, int]:
        """Профиль фразы: сумма ассоциатов всех её слов (слова-самоописание).

        Многословный предмет («столица франции») отвечает профилем всех
        своих слов — так поле видит фразу, а не первое слово.
        """
        row: Dict[str, int] = {}
        for word in words:
            if word in FILLER:
                continue
            for other, weight in self.associates(word):
                row[other] = row.get(other, 0) + weight
        return row

    def common(self, first: List[str], second: List[str]) -> List[Tuple[str, int]]:
        """Общее двух фраз: ассоциаты, встречающиеся у обеих, по минимуму веса.

        Минимум честнее суммы: общая связь — та, что есть у обеих
        сторон («столица» встречалась рядом и с «москва», и с «париж»),
        а не сумма случайных соседей.
        """
        left = self.profile(first)
        right = self.profile(second)
        shared = {word: min(left[word], right[word])
                  for word in left.keys() & right.keys()}
        return sorted(shared.items(),
                      key=lambda item: (-item[1], item[0]))[:TOP_LIMIT]

    def related(self, first: List[str], second: List[str]) -> int:
        """Прямая связь двух фраз: суммарный вес пары их слов (0 — нет)."""
        total = 0
        for one in first:
            if one in FILLER:
                continue
            for other in second:
                if other in FILLER or one == other:
                    continue
                row = self._row(one)
                total += row.get(other, 0)
        return total

    def path(self, first: List[str], second: List[str]):
        """Кратчайший путь между фразами по графу поля: [слово, …] / None.

        Первый вывод НАД полем (шаг 4 столпа, разрыв 6 разбора: вывод
        был ограничен двумя фактами и соседями списка): поиск в ширину
        по совместной встречаемости соединяет предметы цепочкой —
        «москва» и «париж» через «столица» (у обоих она встречается
        рядом). Порядок детерминирован (алфавит на каждом шаге),
        потолки честны: MAX_HOPS шагов, SEARCH_CAP понятий — глубже
        и шире связи тоньше шума, ответ «пути не нашлось». Общее
        слово — путь длиной 1. None — пути нет (или пустые фразы).
        """
        starts = [word for word in first if word not in FILLER]
        targets = {word for word in second if word not in FILLER}
        if not starts or not targets:
            return None
        for word in starts:
            if word in targets:
                return [word]
        frontier = {word: [word] for word in starts}
        seen = set(starts)
        for _hop in range(MAX_HOPS):
            nxt = {}
            for word in sorted(frontier):
                for other in sorted(self._row(word)):
                    if other in seen or other in nxt:
                        continue
                    nxt[other] = frontier[word] + [other]
                    if other in targets:
                        return nxt[other]
            if not nxt or len(seen) + len(nxt) > SEARCH_CAP:
                return None
            seen |= set(nxt)
            frontier = nxt
        return None

    # ---- хранение ----

    def _save(self) -> None:
        """Сохраняет часть речи в файл, если поле долговременное.

        Факт-часть — производная памяти — в файл не пишется: она
        пересобирается из памяти (sync) и всегда согласна с ней.
        Неудачное сохранение не роняет поле: оно живёт дальше в ОЗУ.
        """
        if self._path is not None:
            storage.save_pairs(self._path, self._speech)
