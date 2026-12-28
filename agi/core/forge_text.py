# -*- coding: utf-8 -*-
"""Кузница: тексты ответов монтажа и просьб (этап 432).

Вынесены из forge.py гигиеной потолка 500 строк (файл рос над
потолком методики — прецедент: тексты памяти поиска живут
в forge_memory.py). Тексты — чистые кирпичики: знают предмет,
программу и честные числа, ни про состояние, ни про консоль не
знают; зовёт их forge.try_subject (живая дорога и ночная смена
этапа 432 отвечают одними текстами — правда одна, голос один).

Кирпичики модуля (по методике: вход, выход, функция):

- pair_text(subject, count, names, asked) -> (текст, причина,
  уверенность) — честная просьба различительной пары (спор правд);
- thin_text(subject, asked) -> (текст, причина, уверенность) —
  честная просьба новой пары (материал тонок, правда одна);
- mount_text(subject, steps, examples, green) -> (текст, причина,
  уверенность) — ответ о найденной программе: путь, код, числа;
- relearn_text(subject, steps, examples, green) -> (текст,
  причина, уверенность) — ответ о переученной программе (было/стало).
"""
from __future__ import annotations

from typing import List, Tuple

_Example = Tuple[str, str]


def pair_text(subject: str, count: int, names: List[str],
              asked: int) -> Tuple[str, str, str]:
    """Честная просьба различительной пары (валюта гейта 399)."""
    return ("Ваши примеры подходят не одной моей догадке — их {} ({}). "
            "Одна из них — совпадение, не смысл. Дайте ещё одну пару "
            "«вход = ответ» в ту же просьбу — где догадки расходятся. "
            "Записала в не-умения (спрос: {}).".format(
                count, "; ".join(names), asked),
            "кузница: правды расходятся на пробах ({})".format(subject),
            "не уверен")


def thin_text(subject: str, asked: int) -> Tuple[str, str, str]:
    """Честная просьба новой пары: материал не различает правду."""
    return ("Ваши примеры сводятся к одной правде — так совпадение "
            "не отличить от смысла. Дайте ещё одну пару «вход = ответ» "
            "в ту же просьбу — с другим входом и другим ответом. "
            "Записала в не-умения (спрос: {}).".format(asked),
            "кузница: материал тонок, правда одна ({})".format(subject),
            "не уверен")


def mount_text(subject: str, steps, examples: List[_Example],
               green: int) -> Tuple[str, str, str]:
    """Ответ о найденной программе: путь, код, честные числа.

    ЭТАП 428: развилка показывается своим именем — «если
    одно_слово: обрат, иначе: слова -> перевёрнутые -> слитно»
    (forge_branch.branch_name; плоская программа — прежним
    describe, побитово). ЭТАП 434: поэлементная форма — своим
    именем «каждый: ...» (forge_each.name), solve-строка —
    выражением сборщика (forge_make.each_expression). ЭТАП 441:
    форма «фильтр» — своим именем (forge_filter.name), solve —
    выражением сборщика (forge_make.filter_expression).
    """
    from . import forge_make, forge_search
    from .forge_each import is_each, name as each_name  # форма 434
    from .forge_filter import is_filter, name as filter_name  # 441
    from .forge_knowledge import is_knowledge, name as know_name  # 462
    from .forge_relations import is_relation, name as link_name  # 466
    from .forge_lang import is_branch  # развилка — форма программы

    if is_each(steps):
        shown = each_name(steps)
        solve_line = "def solve(x): return {}".format(
            forge_make._solve_text(steps))
    elif is_filter(steps):
        shown = filter_name(steps)
        solve_line = "def solve(x): return {}".format(
            forge_make.filter_expression(steps))
    elif is_knowledge(steps):
        # ЭТАП 462: форма «знание» — solve принимает ЖИВОЕ знание
        # вторым аргументом (render/forge_apply): таблица — данные,
        # не импорт (правило самодостаточности 158).
        shown = know_name(steps)
        klass = steps[1][1]
        solve_line = ("def solve(x, знание): return «слова класса "
                      "«{}» из живого знания»".format(klass))
    elif is_relation(steps):
        # ЭТАП 466: форма «связь» — solve принимает ЖИВУЮ таблицу
        # связей вторым аргументом: слова материала, чей субъект
        # состоит в связи R со значением Y (данные, не импорт).
        shown = link_name(steps)
        link = " ".join(steps[1])
        solve_line = ("def solve(x, связи): return «слова материала, "
                      "чья правда «{}»»".format(link))
    elif is_branch(steps):
        from .forge_branch import branch_name

        shown = branch_name(steps)
        solve_line = "def solve(x): return {}".format(
            forge_make._branch_expression(steps))
    else:
        shown = forge_search.describe(steps)
        solve_line = "def solve(x): return {}".format(
            forge_make._expression(steps))
    fresh = ", свежая пара тоже" if len(examples) >= 4 else ""
    return ("Такой способности у меня не было — и я НАШЛА её сама "
            "поиском на своём ОБЩЕМ языке (строки, числа, списки): "
            "«{}» = {} ({} из {} примеров сошлись{}). Программа — "
            "настоящий Python: {}. Программа сохранена — переживёт "
            "перезапуск. Теперь спросите «{}: {}» — вычислю.".format(
                subject, shown, green, len(examples), fresh,
                solve_line, subject, examples[0][0]),
            "мой ветвь опыта «{}», найден поиском кузницы: программа "
            "{}".format(subject, shown),
            "уверен")


def relearn_text(subject: str, steps, examples: List[_Example],
                 green: int) -> Tuple[str, str, str]:
    """Ответ о переученной программе: было/стало — откат не молчалив.

    ЭТАП 469 (каскад, вскрыт разведкой tools/explore470_relearn.py):
    format-строка несла ДВА слота при ОДНОМ аргументе — IndexError
    валил всю реплику; путь был недостижим до шва деклараций
    (relearned=True + монтаж кузницей — прежние сцены не гоняли).
    """
    text, reason, confidence = mount_text(subject, steps, examples, green)
    return ("Моя прежняя программа «{}» не воспроизводила новые "
            "примеры — я сняла её и ".format(subject)
            + text[len("Такой способности у меня не было — и "):],
            reason.replace("найден поиском кузницы",
                           "перепринят поиском кузницы"),
            confidence)


def hypo_text(subject: str, program, examples: List[_Example],
              green: int) -> Tuple[str, str, str]:
    """Ответ о выведенном классе: гипотеза честно помечена (473).

    ЭТАП 473 (фронт «единая петля роста», шаг 5 части 15 — «про-
    граммы, пишущие знание»): кузница ВЫВЕЛА класс из материала
    и посадила знание. Гипотеза — вывод, не факт: текст говорит
    это прямо, уверенность «не уверен» (уверенным класс станет,
    когда человек подтвердит — контур подтверждения stated жив:
    услышанная тройка/пачка того же смысла делает вывод фактом).
    """
    from .forge_hypo import is_hypothesis

    if not is_hypothesis(program):
        return mount_text(subject, program, examples, green)
    klass, members = program[1]
    return ("Мои примеры сходятся отбором по классу, которого я "
            "не знала, — я ВЫВЕЛА его из вашего материала: {} — "
            "«{}». Это мой вывод из примеров, не факт: скажете "
            "иначе — выучу правду. Способность «{}» смонтирована "
            "({} из {} примеров сошлись, проверки: {} зелёные). "
            "Теперь спросите «{}: {}» — отвечу отбором.".format(
                ", ".join("«{}»".format(m) for m in members),
                klass, subject, green, len(examples), green,
                subject, examples[0][0]),
            "мой ветвь опыта «{}», найден поиском кузницы: гипотеза "
            "класса «{}» из материала (знание посажено видом "
            "«вывод»)".format(subject, klass),
            "не уверен")


def with_grown(mount: Tuple[str, str, str], revisits,
               grown: List[Tuple[str, str, str]]) -> Tuple[str, str, str]:
    """Ответ монтажа + строки возврата молчаний (этап 430).

    Переехала из forge.py гигиеной потолка 473 (прецедент — свои
    тексты своим модулем): монтаж — не только предмет способности,
    но и возврат выросшего языка к прежним молчаниям (grew): строка
    меры («вернулась к N прежним молчаниям») и строки каждого
    возврата дописываются к тексту ответа. Причины и уверенность —
    монтажа (возврат — работа того же контура, его линии несут
    свои «почему» в тексте). Пустой возврат — ответ монтажа
    побитово прежний.
    """
    if revisits is None and not grown:
        return mount
    lines = []
    if revisits is not None:
        lines.append("Язык моих опор вырос — я вернулась к {} прежним "
                     "молчаниям.".format(revisits))
    for text, _reason, _confidence in grown:
        lines.append(text)
    return (mount[0] + "\n" + "\n".join(lines), mount[1], mount[2])
