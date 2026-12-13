# -*- coding: utf-8 -*-
"""Связи-глаголы: связь выучивается повтором структуры фраз (этап 177).

ЭТАП 177 — продолжение столпа «Единое семантическое пространство»
(docs/Критический разбор.md, разрыв 1). Живая проба сессии
(тридцать шестая, по коду): знание мира в подавляющей части — НЕ
«X это Y», а отношения со своими глаголами: «париж находится
в франции», «кот ест рыбу», «кит живёт в океане». Проба показала,
что ни один механизм такие фразы не слышал: statement требует связи
«это», meaninglisten молчит без поддержки ролей (свежее состояние —
свежий отказ: «берлин столица германии» выучивался только ПОСЛЕ
двух определений со «это»). Фраза «париж находится в франции»
получала запасной ответ — знание о том, ГДЕ находится Париж, было
НЕВЫРАЗИМО в памяти вовсе. Разрыв глубже ветвей ответа: лестница R2
планировала тройки с разными связями («москва — столица — россии»),
но единственной реализованной связью осталась «это» — граф знания
был графом «является», без отношений места, действия, обладания.

Механизм — БЕЗ единого ключевого слова (требование цели 3): связь
узнаётся ПОВТОРОМ СТРУКТУРЫ — общий кусок «находится в», стоящий
СТРОГО МЕЖДУ различающимися сторонами двух фраз («париж»/«москва»
спереди, «франции»/«россии» сзади), выучивается связью. Так ребёнок
слышит «кот на коврике», «мяч на столе» — и понимает, что «на» —
связь. Повтор в ДВУХ фразах = закономерность (MIN_REPEAT — та же
честность, что MIN_SUPPORT/MIN_PEERS); третья фраза разбирается
СРАЗУ — способность слышать растёт от опыта, без правки кода.

Хранение — эволюция данных, не слом (прецедент — тройки этапа 53):
связь-тройка «X — R — Y» пишется ключом-фразой «X R Y»
со значением-хвостом «франции»: запись видна существующим ветвям,
зона фразы закрывается фактом. Выученные связи живут своим складом
(data/relations.json) и переживают перезапуск.

Вопросы по связям (одна валюта с графом знания — шестая дорога):
«где находится париж» — вперёд, «что/кто находится в франции» —
назад; вопросное слово узнаётся существующим словарем roleparse
(никакого нового ключа) и замещает предлог («где находится париж»
без «в»). Детали — agi/core/relquestion.py.

Правила честности:

- связь — ВЫВОД из повтора, не сказанное человеком: первая запись
  о ней помечена «связь понята по повтору — вывод, не факт»;
  уверенность факта — «скорее уверен» (фразы-то сказаны человеком);
- полный дубль фразы не учит связь: повтор самой фразы — не
  доказательство повтора СТРУКТУРЫ (одна и та же фраза — одна запись
  склада; разбор фразы с собственной копией отбрасывается — стороны
  совпадают, нового свидетеля нет);
- связь не выучивается из вопроса: маркер вопроса или речи — фраза
  не кандидат (прецедент — маркеры в stated, этап 167); слова
  обратной цепочки («является») связями не становятся — ветвь
  reversemind не перехватывается;
- неуверенность не притворяется знанием: связи или факта нет —
  честный зов научить, зона живёт (no_answer — как у обратного
  вывода); спор значений одной пары X R Y называется в момент
  записи (dispute_note — та же честность, что у «это»-троек,
  этап 61);
- потолки честны числом (MAX_CANDIDATES, MAX_RELATIONS, MAX_WORDS);
  детерминизм: перебор кандидатов в порядке прихода, связей
  и фактов — по алфавиту (одинаковый опыт даёт одинаковое научение).

Кирпичики модуля (по методике: вход, выход, функция):

- Relations — склад: кандидаты (фразы) и связи (слова + счёт),
  переживает перезапуск (data/relations.json);
- segment(words, other) -> связь / None — общий строго внутренний
  кусок двух фраз (кандидат в связь);
- parse_known(words, relations) -> (субъект, связь, значение) / None —
  разбор фразы известной связью;
- heard(phrase, state) -> (текст, причина, уверенность) / None —
  выслушивание: известная связь разбирает фразу сразу; новая
  выучивается повтором (и задним числом понимает прошлых
  кандидатов); ни то ни другое — фраза кандидат.

Вопросы по выученным связям («где R X», «что R Y», «кто R Y»)
и факты-связи для сводки о слове — вторая половина этапа,
agi/core/relquestion.py (гигиена лимита строк: разделение
по прецеденту perceive.py этапа 174 — выслушивание и вопрос
не мешают друг другу расти).

Модуль — помощник выслушивания (как meaninglisten): знает память,
текст и роли; ни про консоль, ни про хранение путей не знает.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from ..system import files
from . import relatenegate, roleparse, text
# Гигиена этапов 250–251 (потолок 500 строк, прецедент — деление
# statetalk тем же шагом): тексты ответов связей живут в core/
# reltalk.py; вызовы ниже — делегаты (имена продолжают работать
# для старого кода и проверок).
from .reltalk import dispute as _dispute
from .reltalk import known_reply as _known_reply
from .reltalk import learned_reply as _learned_reply

if TYPE_CHECKING:  # AppState — только аннотации: склад не тянет состояние
    from .state import AppState

# Потолок слов во фразе-кандидате: живое высказывание со связью
# коротко («кот ест рыбу» — три слова, «красная площадь находится
# в москве» — пять); длиннее — материал абзаца, его разбирает
# passage, а не выслушивание (та же честность, что MAX_WORDS
# meaninglisten).
MIN_WORDS = 3
MAX_WORDS = 8

# Повтор связи: сколько фраз с общим внутренним куском нужно, чтобы
# кусок стал связью. Одна встреча — совпадение, две — закономерность
# (прецеденты: MIN_SUPPORT meaninglisten, MIN_PEERS аналогии).
MIN_REPEAT = 2

# Потолки склада: кандидаты и связи не растут бесконечно — старшие
# вытесняются (знание живёт в памяти; склад — только строительные
# леса научения). Числа честны и названы в проверках.
MAX_CANDIDATES = 200
MAX_RELATIONS = 100


def _words(phrase: str) -> List[str]:
    """Нормализованные слова фразы (text.normalize — общая валюта)."""
    return text.normalize(phrase).split()


def _speakable(words: List[str]) -> bool:
    """Фраза — высказывание, а не вопрос и не просьба.

    Маркер вопроса или глагол речи в ЛЮБОМ месте перечёркивают
    кандидата: «что ты видел» и «расскажи про кот» не учат связь
    (вопрос не определение — прецедент stated, этап 167; маркеры —
    roleparse: один словарь понимания на всё). Слова обратной
    цепочки («является») тоже не кандидаты: их вопросы живут своей
    ветвью (reversemind) — чужое не перехватывается.
    """
    for word in words:
        if (word in roleparse.QUESTION_WORDS
                or word in roleparse.SPEECH_VERBS
                or word in roleparse.REVERSE_LINKS):
            return False
    return True


def segment(words: List[str], other: List[str]
            ) -> Optional[Tuple[Tuple[str, ...], List[str], List[str],
                                List[str], List[str]]]:
    """Общий строго внутренний кусок двух фраз: (связь, 4 стороны) / None.

    Кусок — наибольший общий непрерывный отрезок слов, который
    в ОБЕИХ фразах не касается ни начала, ни конца: то, что стоит
    СТРОГО МЕЖДУ сторонами. «париж находится в франции» + «москва
    находится в россии» -> связь («находится», «в»). Кусок у начала
    или у конца — не связь: «очень красивый дом» + «очень красивый
    кот» не учат «очень красивый» связью (общая приставка стоит
    спереди, а не между).

    Стороны: слова до куска и после в каждой фразе. Стороны НЕ
    обязаны различаться у обеих фраз сразу: «кот ест рыбу» +
    «кот ест мясо» (субъект общий) — законная встреча связи «ест»;
    разбор с ОДИНАКОВЫМИ сторонами (повтор фразы с собственной
    копией из склада) отсеян вызывающим — нужен новый свидетель.
    Главнее кусок длиннее (более конкретная связь); при равных —
    более ранний (детерминизм). Этап 252 (ревизия 52): сторона,
    КОНЧАЮЩАЯСЯ на «не», — ФАНТОМ («кот не ест мясо» давала сторону
    «кот не»): разбор отбрасывается — «не» перед куском полярность
    фразы, не часть субъекта; «не»-повтор связью не учит.
    """
    best: Optional[Tuple[Tuple[str, ...], List[str], List[str],
                         List[str], List[str]]] = None
    for start in range(1, len(words) - 1):
        for other_start in range(1, len(other) - 1):
            length = 0
            while (start + length < len(words) - 1
                   and other_start + length < len(other) - 1
                   and words[start + length] == other[other_start + length]):
                length += 1
            if length == 0:
                continue
            if best is None or length > len(best[0]):
                best = (tuple(words[start:start + length]),
                        words[:start], words[start + length:],
                        other[:other_start], other[other_start + length:])
    if best is None:
        return None
    _piece, before, after, other_before, other_after = best
    for side in (before, other_before):
        if side and (side[-1] == relatenegate.NOT
                     or " ".join(side).endswith(" " + relatenegate.NOT)):
            return None  # фантомная сторона «X не» — не встреча связи
    return best


def parse_known(words: List[str], relations: "Relations"
                ) -> Optional[Tuple[str, Tuple[str, ...], str]]:
    """Разбор фразы известной связью: (субъект, связь, значение) / None.

    Связь ищется непрерывным куском фразы не в начале (субъект
    настоящий) и не в конце (значение настоящее). Из нескольких
    совпадений главнее ДЛИННЕЕ, при равных — более раннее
    (детерминизм). «париж находится в франции» со связью
    («находится», «в») -> («париж», («находится», «в»), «франции»).
    Этап 252 (ревизия 52): субъект, КОНЧАЮЩИЙСЯ на «не», —
    ФАНТОМ («пингвин не ест рыбу» до этапа писала субъект
    «пингвин не»): разбор честно молчит, отрицание разбирает
    свой кирпичик (relatenegate.negation). Значение с «не»
    НЕ трогается: «кот не спит» — отрицание, а «ест не рыбу» —
    живая речь отрицает и значение (у троек тот же разбор:
    «не» при значении — поправка этапа 251).
    """
    best: Optional[Tuple[str, Tuple[str, ...], str]] = None
    for relation in relations.list_relations():
        size = len(relation)
        for start in range(1, len(words) - size + 1):
            if tuple(words[start:start + size]) != relation:
                continue
            subject = " ".join(words[:start])
            value = " ".join(words[start + size:])
            if not subject or not value:
                continue
            if subject.endswith(" " + relatenegate.NOT) \
                    or subject == relatenegate.NOT:
                continue  # фантомный субъект «X не» — не разбор
            if best is None or size > len(best[1]):
                best = (subject, relation, value)
    return best


class Relations:
    """Склад выученных связей и фраз-кандидатов: data/relations.json.

    Кандидат — фраза без связи «это», которую не понял ни один
    механизм выслушивания: она ждёт повторения своей структуры.
    Связь — выученный внутренний кусок: слова связи, счёт встреч
    и фраза-свидетель (для честной строки «повторилась в «…»»).
    path=None — склад только в ОЗУ (проверки, «статус»: файлы
    не трогаются — тот же договор, что у всех частей состояния).
    """

    def __init__(self, path: Optional[Path] = None):
        """path=None — склад только в ОЗУ; иначе — долговременный."""
        self._path = path
        self._candidates: Dict[str, int] = {}
        self._relations: Dict[str, Dict[str, object]] = {}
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
        candidates = data.get("candidates")
        if isinstance(candidates, dict):
            self._candidates = {
                str(phrase): 1 for phrase in candidates
                if isinstance(phrase, str)}
        relations = data.get("relations")
        if isinstance(relations, dict):
            for key, value in relations.items():
                if (isinstance(key, str) and isinstance(value, dict)
                        and isinstance(value.get("count"), int)
                        and value["count"] >= MIN_REPEAT):
                    self._relations[key] = {
                        "count": value["count"],
                        "example": str(value.get("example", "")),
                    }

    def _save(self) -> None:
        """Сохранение склада; тихая ошибка не роняет научение."""
        if self._path is None:
            return
        files.write_text(
            self._path,
            json.dumps({"candidates": self._candidates,
                        "relations": self._relations},
                       ensure_ascii=False))

    def remember(self, phrase: str) -> None:
        """Фраза — кандидат: ждёт повторения своей структуры."""
        key = text.normalize(phrase)
        if not key or key in self._candidates:
            return
        self._candidates[key] = 1
        while len(self._candidates) > MAX_CANDIDATES:
            oldest = next(iter(self._candidates))
            del self._candidates[oldest]
        self._save()

    def forget(self, phrase: str) -> None:
        """Кандидат понят (стал фактом) — уходит из склада."""
        if self._candidates.pop(text.normalize(phrase), None) is not None:
            self._save()

    def candidates(self) -> List[str]:
        """Кандидаты в порядке прихода (старшие первыми)."""
        return list(self._candidates)

    def learn(self, relation: Tuple[str, ...], example: str) -> None:
        """Выучить связь: рождение = повторы двух фраз-свидетелей.

        Рождение связи уже есть встреча в MIN_REPEAT фразах (текущая
        и свидетель повтора — обе приняты одной проверкой), счёт
        растёт с каждого нового разбора (reinforce); фраза-свидетель
        хранится для честной строки «повторилась в «…»». Дубль фразы
        отсеян раньше (кандидаты не дублируются), разобранная фраза
        уходит из склада — счёт не накручивается повтором одного
        высказывания.
        """
        key = " ".join(relation)
        entry = self._relations.get(key)
        if entry is None:
            if len(self._relations) >= MAX_RELATIONS:
                oldest = next(iter(self._relations))
                del self._relations[oldest]
            entry = {"count": MIN_REPEAT - 1, "example": ""}
            self._relations[key] = entry
        entry["count"] = int(entry["count"]) + 1
        entry["example"] = text.normalize(example)
        self._save()

    def reinforce(self, relation: Tuple[str, ...]) -> None:
        """Разбор фразы известной связью — тоже встреча связи."""
        entry = self._relations.get(" ".join(relation))
        if entry is not None:
            entry["count"] = int(entry["count"]) + 1
            self._save()

    def list_relations(self) -> List[Tuple[str, ...]]:
        """Выученные связи списками слов (алфавит — детерминизм)."""
        return sorted(tuple(key.split()) for key in self._relations)

    def count_relations(self) -> int:
        """Сколько связей выучено (для «статуса» и проверок)."""
        return len(self._relations)

    def count_candidates(self) -> int:
        """Сколько кандидатов ждёт повтора (для «статуса» и проверок)."""
        return len(self._candidates)


def fact_key(subject: str, relation: Tuple[str, ...], value: str) -> str:
    """Ключ памяти для связи-тройки: фраза «X R Y» (прецедент — тройки).

    Значение факта — хвост Y: «париж находится в франции» = «франции»
    (отображается существующими ветвями, как «X это Y» = «Y»).
    """
    return " ".join([text.normalize(subject), " ".join(relation),
                     text.normalize(value)])


def _store(state: AppState, subject: str, relation: Tuple[str, ...],
           value: str) -> None:
    """Вписать связь-тройку фактом «из разговора» (единый вход памяти).

    Повторное услышанное не перезаписывает вид знания (проверка та
    же, что у stated): TALK остаётся TALK. Событие научения пишется
    в летопись той же строкой, что у определений (bio.note, этап 108).
    """
    from . import bio, factkind  # лениво: склад без фактов в проверках

    key = fact_key(subject, relation, value)
    if state.memory.kind(key) == factkind.TALK:
        return
    state.memory.set_fact(key, text.normalize(value), factkind.TALK)
    state.bio.note("из разговора", text.normalize(subject))


def heard(phrase: str, state: AppState
          ) -> Optional[Tuple[str, str, str]]:
    """Выслушать фразу связью: (текст, причина, уверенность) / None.

    Порядок честности — тот же, что у выслушивания (stated): фраза
    со связью «это» и догадка по ролям разобраны РАНЬШЕ (этот вход
    получает их остаток); известная связь разбирает фразу сразу;
    новая выучивается повтором (и задним числом понимает прошлых
    кандидатов той же структуры); ни то ни другое — фраза кандидат,
    ответ None: фраза идёт обычным путём мышления и живёт зоной,
    как жила.
    """
    words = _words(phrase)
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if not (MIN_WORDS <= len(words) <= MAX_WORDS):
        return None
    if not _speakable(words):
        return None
    # Этап 250 (ревизия 51): фраза с вопросительной интонацией —
    # вопрос, не утверждение; связь НЕ выучивается и НЕ пишет факт
    # по расспросу («лондон находится в британии?» — спрос, не
    # рассказ: живая проба ДО кода писала факт «из разговора»).
    # Ворота здесь, а не в _words: интонация — свойство ФРАЗЫ,
    # не её нормализованных слов (нормализация знак режет —
    # кирпичик text.asked читает сырую фразу).
    if text.asked(phrase):
        return None
    # Этап 252 (ревизия 52, проба ДО кода — tools/probe252_before.py):
    # «не» перед выученной связью — отрицание действия, разбирается
    # РАНЬШЕ позитивного пути (до этапа «пингвин не ест рыбу» писала
    # позитивный факт с ФАНТОМНЫМ субъектом «пингвин не»).
    from . import relatenegate  # лениво: та же изоляция, что opinion

    denied = relatenegate.deny_known(state, phrase)
    if denied is not None:
        return denied

    relations: Relations = state.relations
    known = parse_known(words, relations)
    if known is not None:
        subject, relation, value = known
        _store(state, subject, relation, value)
        relations.reinforce(relation)
        relations.forget(phrase)
        reply = _known_reply(subject, relation, value)
        return (reply[0] + _dispute(state, subject, relation),
                reply[1], reply[2])

    learned = _learn_by_repeat(words, phrase, state)
    if learned is not None:
        return learned
    relations.remember(phrase)
    return None


def _learn_by_repeat(words: List[str], phrase: str, state: AppState
                     ) -> Optional[Tuple[str, str, str]]:
    """Выучить связь повтором структуры: ответ с пометкой / None.

    Прошлые кандидаты перебираются в порядке прихода: общий строго
    внутренний кусок (длиннее — главнее) становится связью, ОБЕ
    фразы-свидетеля становятся фактами, остальные кандидаты той же
    структуры понимаются задним числом тоже (научение — не только
    о текущей фразе).
    """
    relations: Relations = state.relations
    best: Optional[Tuple[Tuple[str, ...], str, str, str, str, str]] = None
    for candidate in relations.candidates():
        other = _words(candidate)
        if not (MIN_WORDS <= len(other) <= MAX_WORDS):
            continue
        if other == words:
            continue  # дубль фразы: не доказательство повтора (себя)
        found = segment(words, other)
        if found is None:
            continue
        piece, before, after, other_before, other_after = found
        subject = " ".join(before)
        value = " ".join(after)
        witness_subject = " ".join(other_before)
        witness_value = " ".join(other_after)
        if not subject or not value:
            continue
        if not witness_subject or not witness_value:
            continue
        if subject == witness_subject and value == witness_value:
            continue  # один и тот же разбор — нового повтора нет
        if best is None or len(piece) > len(best[0]):
            best = (piece, candidate, subject, value,
                    witness_subject, witness_value)
    if best is None:
        return None
    piece, witness, subject, value, witness_subject, witness_value = best
    relations.learn(piece, witness)
    _store(state, subject, piece, value)
    _store(state, witness_subject, piece, witness_value)
    relations.forget(witness)
    relations.forget(phrase)
    applied = _apply_backlog(state)
    reply = _learned_reply(piece, witness, subject, value, applied)
    return (reply[0] + _dispute(state, subject, piece),
            reply[1], reply[2])


def _apply_backlog(state: AppState) -> int:
    """Задний счёт: прошлые кандидаты с известными связями — факты.

    Возвращает число понятых задним числом фраз (для честной строки
    «и ещё N прошлых фраз поняла задним числом»). Кандидат понят,
    если его разбор известной связью дал непустые стороны.
    """
    relations: Relations = state.relations
    understood = 0
    for candidate in relations.candidates():
        words = _words(candidate)
        known = parse_known(words, relations)
        if known is None:
            continue
        subject, relation, value = known
        _store(state, subject, relation, value)
        relations.forget(candidate)
        understood += 1
    return understood
