# -*- coding: utf-8 -*-
"""Цепной вывод по связям-глаголам: транзитивность, выученная опытом (этап 178).

Шаг 7 столпа «Единое семантическое пространство» (Глобальные планы —
уровень 10; docs/Критический разбор.md, разрыв 1 — честный остаток
этапа 177): связи-глаголы выучены («москва находится в россии»,
«россия находится на земле» — факты есть), но вывод по ним ходил
ТОЛЬКО на прямой факт — «где находится москва» отвечал «россии»,
а «москва находится на земле» было невыговаримо выводом вовсе
(живая проба сессии, тридцать седьмой). Человек из двух фраз делает
третью легко; граф знания без транзитивности — список записей,
не рассуждение.

ГЛАВНОЕ РЕШЕНИЕ ЭТАПА: транзитивность НЕ глобальная константа
(план прямо требует: «выучивается повтором пути, как связь сама»).
«Кот ест рыбу» + «рыба ест червяка» -> «кот ест червяка» — ложная
транзитивность, и она бы отравила память: у каждого семейства связей
своя природа, и она узнаётся ИЗ ОПЫТА. Свидетель-путь: память хранит
ТРИ факта одного семейства — «X R M» + «M R Z» + «X R Z» (путь
и его составленный итог вместе — путь «повторился» своим итогом).
Два разных свидетеля (MIN_WITNESS — та же честность, что MIN_REPEAT
связей и MIN_PEERS аналогии: одна встреча — совпадение, две —
закономерность) — и семейство («находится» — первое слово связи)
выучено транзитивным; НИ ОДНОЙ константы в коде о природе связей.
Так способность рассуждать растёт от опыта сама — прецедент этапа
177 (связь из повтора структуры) поднят на ступень: из повтора
выучивается не только слово связи, но и свойство семейства.

Механизм:

1. РАЗБОР: фраза разбирается выученными связями (relationlisten.
   parse_known — общий кирпичик) — «москва находится на земле» ->
   (москва, («находится», «на»), земле). Вопросы и просьбы не входят
   (один словарь roleparse, как у выслушивания): «где находится
   париж» живёт своей дорогой (relquestion отвечает раньше);
2. СЕМЕЙСТВО: первое слово связи («находится» у «находится в»
   и «находится на» — одно семейство места); рёбра графа — все
   факты этого семейства в памяти; понятия рёбер сводятся КОРНЯМИ
   слов (morph.stem: значение связи живёт в падеже — «в британии»,
   а субъект того же понятия — «британия находится»; без корней
   рёбра не сходятся вовсе — живая находка пробы этапа);
3. СВИДЕТЕЛИ: сколько троек-путей с итогом есть у семейства —
   столько и есть (потолок EDGE_CAP назван числом); меньше
   MIN_WITNESS — семейство не транзитивно, цепь честно молчит;
4. ПОИСК: обход в ширину от X до Z по рёбрам семейства (короткие
   пути раньше длинных, посещённые не повторяются, потолки DEPTH
   и VISIT_CAP — та же честность, что у chainthink, этап 161);
   путь обязан нести минимум ДВА ребра: одно — уже не вывод,
   а прямой факт (relquestion/factanswer ответили бы раньше);
5. ПОДТВЕРЖДЕНИЕ: повтор фразы после ответа — подтверждение
   (pending.take, этап 178): выведенное становится фактом от слов
   человека, ответ честно называет подтверждение; подтверждённая
   цепь — новый свидетель-путь (транзитивность семейства растёт
   от подтверждений сама).

Правила честности:

- ответ помечен «Вывод, не факт» и называет длину пути: «мой вывод
  из 2 фактов» (путь построчно, у каждого факта — вид знания);
- уверенность «не уверен»: выведено, а не дано (валюта chainthink);
- фраза не закрывается (no_answer: причина «вывод по связи» —
  зона живёт до научения, как у всех выводов);
- не-транзитивное семейство молчит: фраза идёт обычным путём
  выслушивания (relationlisten запишет факт) — ложных цепей нет;
- потолки названы числами: DEPTH (рёбер в пути), VISIT_CAP (понятий
  в обходе), EDGE_CAP (рёбер семейства в свидетелях) — за границей
  честное молчание, а не вечный перебор;
- детерминизм: рёбра — по алфавиту ключей памяти, свидетели —
  множеством троек (одинаковый опыт даёт одинаковый вывод).

Кирпичики модуля (по методике: вход, выход, функция):

- family(relation) -> str — семейство связи (первое слово);
- edges(state, family) -> [(субъект, связь, значение)] — рёбра
  семейства из фактов памяти;
- witnesses(state, family) -> int — сколько троек-путей с итогом
  есть у семейства (свидетели транзитивности);
- chainable(state, family) -> bool — выучено ли семейство
  транзитивным (свидетелей не меньше MIN_WITNESS);
- path(state, family, x, z) -> [(субъект, связь, значение), …] /
  None — кратчайшая цепочка рёбер семейства от X до Z;
- reply(phrase, state) -> (текст, причина, уверенность) / None —
  ответ цепным выводом по связи (или подтверждение повтором).

Модуль — ветвь вывода рядом с chainthink (та же валюта: путь
показан построчно, вывод честно слабее факта). Знает память, склад
связей, roleparse и text; ни про консоль, ни про хранение путей
он не знает.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from . import factkind, morph, relationlisten, roleparse, text

if TYPE_CHECKING:  # AppState — только аннотации: ветвь не тянет состояние
    from .state import AppState

# Сколько РЁБЕР допускается в одном пути (потолок рассуждения —
# та же честность, что chainthink.MAX_DEPTH: путь длиннее — честный
# None, а не вечный поиск).
MAX_DEPTH = 4

# Сколько понятий обойти поиском (потолок перебора, chainthink.
# VISIT_CAP — та же валюта).
VISIT_CAP = 500

# Сколько рёбер семейства смотрит подсчёт свидетелей (потолок:
# «сколько ест» у зоопарка из 10 000 фраз — не повод вечного счёта).
EDGE_CAP = 500

# Сколько свидетелей-путей выучивают семейство транзитивным.
# Одна встреча — совпадение, две — закономерность (MIN_REPEAT связей,
# MIN_PEERS аналогии, MIN_EXAMPLES зрения — одна честность на всё
# обобщение проекта).
MIN_WITNESS = 2

Edge = Tuple[str, Tuple[str, ...], str]


def _concept(side: str) -> str:
    """Ключ понятия стороны: корни слов (морфология не рвёт граф).

    Значение связи живёт в падежной форме («в британии»), субъект —
    в именительной («британия находится…»): без нормализации рёбра
    не сходятся вовсе (живая находка пробы этапа — «британии»
    и «британия» не одно понятие для точного сравнения). Корни —
    общий кирпичик морфологии (morph.stem, тот же, что у фактов
    по форме и свободного применения): «россии»/«россия» -> «росси».
    Ответ показывает ПОВЕРХНОСТНЫЕ стороны рёбер как записаны;
    корень — только ключ графа.
    """
    return " ".join(morph.stem(word) for word in side.split())


def family(relation: Tuple[str, ...]) -> str:
    """Семейство связи: первое слово («находится в» -> «находится»).

    Семейство — общая природа связи: «находится в» и «находится на»
    — одно место; «ест» — другое. Транзитивность выучивается
    по семейству, а не по каждому написанию связи отдельно.
    """
    return relation[0] if relation else ""


def _statement(words: List[str]) -> bool:
    """Фраза — высказывание-утверждение, а не вопрос и не просьба.

    Один словарь понимания на всё (roleparse): маркер вопроса, глагол
    речи или слово обратной цепочки перечёркивают утверждение —
    «где находится париж» и «скажи где париж» живут своими дорогами
    (relquestion, reversemind), цепь их не перехватывает. То же
    правило, что у выслушивания связей (relationlisten._speakable).
    """
    for word in words:
        if (word in roleparse.QUESTION_WORDS
                or word in roleparse.SPEECH_VERBS
                or word in roleparse.REVERSE_LINKS):
            return False
    return True


def edges(state: AppState, family_name: str) -> List[Edge]:
    """Рёбра семейства из фактов памяти: [(субъект, связь, значение)].

    Факт-связь «X R Y» — ключ-фраза памяти; ключи, содержащие слово
    семейства, разбираются выученными связями (parse_known — общий
    кирпичик), разборы этого семейства становятся рёбрами. Порядок —
    алфавит ключей памяти (детерминизм). Потолок EDGE_CAP: семейство
    больше потолка — рёбер нет (честное молчание, не вечный счёт).
    """
    found: List[Edge] = []
    for key, _value in state.memory.items():
        words = key.split()
        if family_name not in words:
            continue  # быстрый фильтр: связи семейства содержат его слово
        known = relationlisten.parse_known(words, state.relations)
        if known is None or family(known[1]) != family_name:
            continue
        found.append(known)
        if len(found) >= EDGE_CAP:
            return []  # за потолком семейство слишком велико — молчание
    return found


def witnesses(state: AppState, family_name: str) -> int:
    """Сколько свидетелей-путей у семейства: троек «путь + итог».

    Свидетель — три факта семейства: «X R M» + «M R Z» + «X R Z» —
    путь и его составленный итог, встретившиеся вместе (повтор пути
    итогом). Стороны сводятся корнями (британии/британия — одно
    понятие: падеж значения не разрывает путь). Количество
    уникальных троек понятий (X, M, Z); порядок не важен —
    множество. Это и есть «повтор пути, как связь сама»: пока память
    не показала ДВА разных пути с итогами, семейство не транзитивно.
    """
    family_edges = edges(state, family_name)
    outs: Dict[str, List[str]] = {}
    pairs = set()
    for subject, _relation, value in family_edges:
        outs.setdefault(_concept(subject), []).append(_concept(value))
        pairs.add((_concept(subject), _concept(value)))
    seen = set()
    for subject, _relation, middle in family_edges:
        for goal in outs.get(_concept(middle), []):
            if (_concept(subject), goal) in pairs:
                seen.add((_concept(subject), _concept(middle), goal))
    return len(seen)


def chainable(state: AppState, family_name: str) -> bool:
    """Выучено ли семейство транзитивным: свидетелей не меньше двух."""
    return witnesses(state, family_name) >= MIN_WITNESS


def path(state: AppState, family_name: str, x: str, z: str
         ) -> Optional[List[Edge]]:
    """Кратчайшая цепочка рёбер семейства от X до Z / None.

    Обход в ширину от X (короткие пути — раньше длинных); посещённые
    понятия не повторяются (циклы памяти не водят поиск по кругу);
    потолки DEPTH и VISIT_CAP держат перебор мгновенным. Понятия
    сводятся корнями (британии/британия — одно), поверхности рёбер
    показываются в ответе как записаны. Путь обязан нести минимум
    ДВА ребра: одно — прямой факт, его отвечает relquestion раньше
    (вопрос о знании главнее вычислений).
    """
    adjacency: Dict[str, List[Edge]] = {}
    for edge in edges(state, family_name):
        adjacency.setdefault(_concept(edge[0]), []).append(edge)
    goal = _concept(z)
    queue: List[Tuple[str, List[Edge]]] = [(_concept(x), [])]
    visited = {_concept(x)}
    while queue and len(visited) < VISIT_CAP:
        word, walked = queue.pop(0)
        for edge in adjacency.get(word, []):
            target = _concept(edge[2])
            if not target or target in visited:
                continue
            reached = walked + [edge]
            if target == goal:
                if len(reached) >= 2:
                    return reached
                continue  # одно ребро — прямой факт, не вывод
            visited.add(target)
            if len(reached) < MAX_DEPTH:
                queue.append((target, reached))
    return None


def _line(subject: str, relation: Tuple[str, ...], value: str,
          kind: str) -> str:
    """Строка факта-связи с видом знания: «X — R — Y (из разговора)».

    Метки вида — та же честность, что у спора связей (relquestion.
    dispute_note) и троек (triples.line): вывод, разговор, текст,
    файл — у каждого своя пометка, у факта — никакой.
    """
    normalized = factkind.normalize(kind or factkind.FACT)
    if normalized == factkind.INFERENCE:
        mark = " (мой вывод)"
    elif normalized == factkind.TALK:
        mark = " (из разговора)"
    elif normalized == factkind.TEXT:
        mark = " (из вашего текста)"
    elif factkind.is_file(normalized):
        mark = " (из файла «{}»)".format(factkind.file_name(normalized))
    else:
        mark = ""
    return "«{}» — {} — «{}»{}".format(
        subject, " ".join(relation), value, mark)


def _confirm(state: AppState, subject: str, relation: Tuple[str, ...],
             value: str) -> Tuple[str, str, str]:
    """Подтверждение повтором: выведенное становится фактом (этап 178).

    Обещание «если верно — просто скажите мне» сдержано: фраза
    пришла повтором после ответа выводом (pending.take уже снят
    вызывающим). Факт пишется видом «факт» — сказанное человеком
    прямо, доказательство (прецедент — подтверждение вывода в stated);
    спор значений называется тут же (dispute_note, как при записи
    выслушиванием); летопись роста видит событие «из разговора».
    """
    from . import bio, relquestion  # лениво: без циклов импортов

    key = relationlisten.fact_key(subject, relation, value)
    if state.memory.get_fact(key) is None:
        state.memory.set_fact(key, text.normalize(value), factkind.FACT)
    state.bio.note("из разговора", text.normalize(subject))
    reply = ("Услышал и подтверждаю: «{}» — {} — «{}» — мой вывод "
             "стал фактом от ваших слов.".format(
                 subject, " ".join(relation), value))
    note = relquestion.dispute_note(state, subject, relation)
    if note:
        reply += " " + note
    return (reply,
            "подтверждение цепного вывода: {} = {}".format(
                key, text.normalize(value)),
            "уверен")


def reply(phrase: str, state: AppState
          ) -> Optional[Tuple[str, str, str]]:
    """Ответ цепным выводом по связи: (текст, причина, уверенность) / None.

    Фраза-вопрос — утверждение «X R Y» (выученная связь R, прямого
    факта нет — его ответили бы раньше). Семейство связи выучено
    транзитивным (два свидетеля-пути в памяти) — путь X -> … -> Z
    по рёбрам семейства отвечает сам: цепочка показана построчно,
    длина названа честно («мой вывод из 2 фактов»), уверенность
    «не уверен», пометка «Вывод, не факт» и обещание подтверждения
    повтором (pending). Повтор фразы — подтверждение: выведенное
    становится фактом от слов человека. None — фраза не утверждение,
    связь не выучена, семейство не транзитивно или пути нет (фраза
    идёт обычным путём мышления, как раньше).
    """
    words = text.normalize(phrase).split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if not (relationlisten.MIN_WORDS <= len(words)
            <= relationlisten.MAX_WORDS):
        return None
    if not _statement(words):
        return None
    known = relationlisten.parse_known(words, state.relations)
    if known is None:
        return None
    subject, relation, value = known
    # Подтверждение повтором (этап 178, общий кирпичик с chainthink):
    # обещание проверяется ДО поиска — подтверждение срабатывает
    # и когда путь уже не найти (знание могло уйти: человек всё равно
    # сказал — это учат, а не выводят).
    if state.pending.take(text.normalize(phrase)):
        return _confirm(state, subject, relation, value)
    if not chainable(state, family(relation)):
        return None
    walked = path(state, family(relation), subject, value)
    if walked is None:
        return None
    state.pending.note(text.normalize(phrase))
    return _chain_reply(state, subject, relation, value, walked)


def _chain_reply(state: AppState, subject: str, relation: Tuple[str, ...],
                 value: str, walked: List[Edge]) -> Tuple[str, str, str]:
    """Ответ цепным выводом: путь построчно, честная длина и пометка.

    Тот же тон, что у chainthink («мой вывод из N фактов»), только
    рёбра — связи-глаголы, и у каждого ребра — свой вид знания.
    Причина начинается с «вывод по связи» — по ней no_answer честно
    держит зону живой, а статистика методов и модель ветвей видят
    ветвь своей строкой (answerkind).
    """
    link = " ".join(relation)
    count = len(walked)
    steps = "\n".join(
        "— {}".format(_line(one, rel, two,
                            state.memory.kind(
                                relationlisten.fact_key(one, rel, two))
                            or factkind.FACT))
        for one, rel, two in walked)
    shown = " → ".join(
        "«{}»".format(middle) for _one, _rel, middle in walked[:-1])
    answer = ("«{}» — {} — «{}» — мой вывод из {} фактов (путь: {}):\n{}\n"
              "Вывод, не факт; если верно — просто скажите мне: "
              "«{} {} {}».".format(
                  subject, link, value, count, shown, steps,
                  subject, link, value))
    reason = "вывод по связи: из {} фактов: {}".format(
        count, " + ".join(
            "«{}» {} «{}»".format(one, " ".join(rel), two)
            for one, rel, two in walked))
    return answer, reason, "не уверен"
