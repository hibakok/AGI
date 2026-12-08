# -*- coding: utf-8 -*-
"""Обратный вывод: кто является X — поиском против рёбер знания (этап 163).

Оставшийся честный предел разрыва 6 (docs/Критический разбор.md, ревизия
07.12.2026): цепной вывод этапа 161 отвечает только «X это Y» — путём
ОТ X К Y (вперёд по графу знания). Человек же спрашивает и в обратную
сторону: «что является местом» при памяти «москва это столица россии» +
«столица россии это главный город» + «главный город это место» —
вопрос про тех, КТО место: ответ «москва — мой вывод из 2 фактов»
(москва → столица россии → главный город → место, против рёбер).
Живая проба до этапа: тот же вопрос получал запасной отказ — слова
вопроса («является») маркером не были, обратного поиска в коде не было
ВООБЩЕ (grep «reverse» в ветвях мышления — только referenced_by этапа 10,
тот смотрит РОВНО на одних значениях и молчит на формах слов).

Этап 163 закрывает обе половины:

1. РАЗБОР вопроса (roleparse.REVERSE_LEADS): оборот «что/кто является
   X», «что/кто считается X» — спрос об ИСТОКАХ понятия. «Является»
   добавлено и в маркеры вопросов (roleparse.MARKERS): раньше слово
   ломало понимание ролей («что является местом» не разбиралось вовсе);
2. ПОИСК против рёбер (обратный обход в ширину): от понятия X вверх
   по рёбрам «Y это X» — кто приводит в X. Прямой сосед (один шаг)
   — честный ответ «сосед и является»; глубже — вывод «X является
   через N фактов» с построчным путём, потолки MAX_DEPTH/VISIT_CAP
   те же, что у цепного вывода (одна валюта честности на оба
   направления).

Правила честности (та же валюта, что у цепного вывода этапа 161):

- ответ различает прямого соседа (один шаг — «он и является») и вывод
  (два и больше шагов — «Вывод, не факт», уверенность «не уверен»);
- путь показан построчно, длина названа числом;
- фраза выводом не закрывается (no_answer: зона живёт до научения);
  прямой сосед — настоящий ответ, фразу закрывает;
- потолки названы числами (MAX_DEPTH, VISIT_CAP — те же константы
  принципы: не нашлось быстро — не нашлось).

Кирпичики модуля (по методике: вход, выход, функция):

- reverse(memory, x) -> список путей [[(ключ, значение, вид), …], …]:
  кто приводит в X, по росту длины пути (прямые соседи — первыми);
- reverse_reply(memory, phrase) -> (текст, причина, уверенность) /
  None: ответ на вопрос «что/кто является X»;
- is_reverse(phrase) -> bool: правда ли, что фраза — обратный вопрос.

Модуль — ветвь вывода рядом с chainthink (тот ищет ВПЕРЁД от X к Y,
этот — НАЗАД от X к истокам; один граф, два направления). Знает text,
triples, factkind, roleparse и Memory; ни про консоль, ни про
состояние он не знает.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import factkind, morph, roleparse, text, triples
from .memory import Memory

# Потолки обратного поиска — те же числа, что у цепного вывода
# (chainthink): одна валюта честности на оба направления рассуждения.
# Плюс свой потолок ответов: сколько истоков показать (человек
# спросил «кто», а не «перечисли всё» — остальное честно числом).
MAX_DEPTH = 3
VISIT_CAP = 500
SHOWN = 3


def _reverse_adjacency(memory: Memory) -> dict:
    """Обратная смежность: цель -> [(ключ, значение, источник)].

    Один проход по памяти: каждое ребро «источник это цель» лежит
    в списке цели. Порядок устойчив — memory.items идёт по алфавиту
    ключей; список строится один раз на вопрос (замер этапа: 2000
    фактов — 1.5 мс, звезда из 500 входящих — весь обход 2 мс).
    """
    adjacency: dict = {}
    for key, value in memory.items():
        x, _link, y = triples.from_pair(key, value)
        target = text.normalize(y)
        if not target:
            continue
        adjacency.setdefault(target, []).append(
            (key, value, text.normalize(x)))
    return adjacency


def _resolve(memory: Memory, asked: str) -> Optional[str]:
    """Понятие графа для спрошенного: точное или по корню / None.

    «Местом» спрашивается формой — граф знает понятие «место»
    (morph.alike, тот же кирпичик, каким форма работала у вопросов
    ролей и поля). Точного понятия нет и корня нет — None: против
    несуществующей вершины искать нечего. Многословный предмет
    («главным городом») сверяется пословно.
    """
    start = text.normalize(asked)
    if not start:
        return None
    adjacency = _reverse_adjacency(memory)
    if start in adjacency:
        return start
    words = [word for word in start.split() if word]
    for target in adjacency:
        others = target.split()
        if len(others) != len(words):
            continue
        if all(morph.alike(one, other)
               for one, other in zip(words, others)):
            return target
    return None


def reverse(memory: Memory, x: str) -> List[List[Tuple[str, str, str]]]:
    """Пути К понятию X против рёбер: по росту длины (прямые раньше).

    Каждый путь — цепочка фактов «исток это … это X»: обратный обход
    в ширину от X вверх. Прямые соседи (один шаг) идут первыми —
    честный порядок «кто является X»: сосед очевиднее вывода. Внутри
    одной длины порядок алфавитный (истоки — по алфавиту). Потолки:
    MAX_DEPTH шагов вверх, VISIT_CAP понятий — дальше честно пусто.
    Форма слова («местом») приводится к понятию графа корнем —
    тот же кирпичик морфологии, что у всех ветвей.
    """
    start = _resolve(memory, x)
    if start is None:
        return []
    adjacency = _reverse_adjacency(memory)
    results: List[List[Tuple[str, str, str]]] = []
    # Первый уровень — сами входящие рёбра X (истоки — по алфавиту).
    frontier = [(source, [(key, value, memory.kind(key) or factkind.FACT)])
                for key, value, source in adjacency.get(start, ())]
    frontier.sort(key=lambda item: item[0])
    visited = {start}
    queue: List[Tuple[str, List[Tuple[str, str, str]]]] = frontier
    for source, walked in queue:
        visited.add(source)
        results.append(walked)
    depth = 1
    while queue and depth < MAX_DEPTH:
        nxt: List[Tuple[str, List[Tuple[str, str, str]]]] = []
        for source, walked in list(queue):
            for key, value, upper in adjacency.get(source, ()):
                if upper in visited:
                    continue
                visited.add(upper)
                nxt.append((upper, walked + [
                    (key, value, memory.kind(key) or factkind.FACT)]))
                if len(visited) > VISIT_CAP:
                    return results
        nxt.sort(key=lambda item: item[0])
        for source, walked in nxt:
            results.append(walked)
        queue = nxt
        depth += 1
    return results


def is_reverse(phrase: str) -> bool:
    """Правда ли, что фраза — обратный вопрос «что/кто является X».

    Один источник правды об оборотах: roleparse.REVERSE_LEADS —
    разбор и мышление не расходятся в узнавании вопроса (прецедент —
    field.is_question).
    """
    return roleparse.is_reverse(phrase)


def reverse_reply(memory: Memory,
                  phrase: str) -> Optional[Tuple[str, str, str]]:
    """Ответ на обратный вопрос «что/кто является X»: (текст, причина, уверенность) / None.

    None — фраза не обратный вопрос (обычный путь мышления). Иначе:
    понятие вынимается из оборота, ищутся истоки. Прямой сосед один —
    «он и является» (настоящий ответ, уверенность «скорее уверен» —
    выведено понимание оборота, не сам факт). Соседей несколько —
    честный список с числом. Глубже — вывод с построчным путём
    («мой вывод из N фактов», «Вывод, не факт», «не уверен»).
    Пусто — честное «никто не является»: не выдумывать истоков.
    """
    subject = roleparse.reverse_subject(phrase)
    if subject is None:
        return None
    # Понятие графа для спрошенной формы: «местом» -> «место» — ответ
    # называет ПОНЯТИЕ, как его знает память (зова спрашивали формой,
    # знание живёт в канонической записи).
    resolved = _resolve(memory, subject)
    if resolved is None:
        reply = ("Никто не является «{}» по моему знанию — я не нашла "
                 "ни одного истока. Расскажите: «Y это {}» — и вопрос "
                 "сможет ответить.").format(subject, subject)
        return reply, "обратный вывод: истоков нет", "не уверен"
    paths = reverse(memory, subject)
    if not paths:
        reply = ("Никто не является «{}» по моему знанию — я не нашла "
                 "ни одного истока. Расскажите: «Y это {}» — и вопрос "
                 "сможет ответить.").format(subject, resolved)
        return reply, "обратный вывод: истоков нет", "не уверен"
    word = "является"
    direct = [walk for walk in paths if len(walk) == 1]
    deep = [walk for walk in paths if len(walk) > 1]
    lines: List[str] = []
    if direct:
        names = [triples.from_pair(walk[0][0], walk[0][1])[0]
                 for walk in direct[:SHOWN]]
        if len(direct) == 1:
            one, two, kind = direct[0][0]
            lines.append("Прямо {} «{}»:\n{} — {}".format(
                word, resolved,
                triples.line(one, two, kind or factkind.FACT),
                "прямой факт, не вывод" if kind == factkind.FACT
                else "вид знания: {}".format(
                    factkind.normalize(kind))))
        else:
            tail = (" и ещё {}".format(len(direct) - SHOWN)
                    if len(direct) > SHOWN else "")
            lines.append("Прямо {} «{}» — {}: {}{}.".format(
                word, resolved, len(direct),
                ", ".join("«{}»".format(one) for one in names), tail))
    if deep and len(direct) < SHOWN:
        shown_deep = deep[:SHOWN - len(direct)]
        for walk in shown_deep:
            count = len(walk)
            steps = "\n".join(
                "— {}".format(triples.line(one, two, kind or factkind.FACT))
                for one, two, kind in walk)
            source = triples.from_pair(walk[0][0], walk[0][1])[0]
            lines.append("«{}» — мой вывод из {} фактов:\n{}\n"
                         "Вывод, не факт; если верно — просто скажите: "
                         "«{} это {}».".format(
                             source, count, steps, source, resolved))
    if deep and len(direct) >= SHOWN:
        lines.append("Есть и более длинные выводы к «{}» — спросите "
                     "глубже.".format(resolved))
    reply = "\n".join(lines)
    if direct and not deep:
        return reply, "обратный вывод: прямой сосед", "скорее уверен"
    return reply, "обратный вывод: истоки поиском против рёбер", \
        "не уверен"
