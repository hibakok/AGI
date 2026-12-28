# -*- coding: utf-8 -*-
"""Кузница: вся петля способности на общем языке (этап 426).

КОРЕННОЕ ИСПРАВЛЕНИЕ (задача «программа пишет программы», уровень 10
«Глобальных планов»): единственный орган само-программирования —
синтез — был замкнутым миром строк (47 готовых кирпичей; фильтры,
карты и свёртки над списками и числами невыразимы — живая проба ДО
кода, tools/probe426_before.py: отказы и глухота). Кузница — ОТКРЫТАЯ
основа: маленькие ортогональные примитивы над типами (строка/число/
список, forge_lang), поиск композиции по примерам с ЧЕТЫРЬМЯ
универсальными гейтами честности (forge_search — вместо десятков
предметных гейтов), сборка НАСТОЯЩЕГО Python-модуля (forge_make)
и принятие той же петлёй песочницы (sandbox.make): монтаж ветвью
опыта, летопись роста, снятие не-умений, методстат и поглощение —
БЕЗ новых механизмов (мост этапа 425 работает для кузницы даром).

ДВА ШВА интеграции (оба — только в точке, где прежний путь молчит;
ответы синтеза и его гейтов побитово прежние):

- synthesis.reply, разбор не удался (parse None): после честного
  «мало примеров» synteach — forge.reply пробует свой разбор
  (материал чисел и списков прежним разбором не брался вовсе);
- synthesis.reply, поиск не нашёл: ДО записи спроса — forge.
  try_subject: нашла — монтаж и ответ; не нашла — прежний отказ.

Кузница пишет программы НАСТОЯЩИМ Python-кодом: ответ монтажа
показывает solve-строку (требование 9 цели: код — артефакт).

Реестр data/forge.json (переживает перезапуск, восстанавливается
песочницей при первом скане — та же валюта, что data/synthesis.json):
предмет -> шаги программы + примеры; чертёж пересобирается
детерминированно, файлы кирпичиков перепроверяются заново (иммунная
система жива: битый файл не монтируется).

Кирпичики модуля (по методике: вход, выход, функция):

- parse(phrase) -> (предмет, примеры) / None — просьба с примерами
  кузницы (гигиена потолка — forge_parse, потолки там же);
- reply(phrase, state) -> (текст, причина, уверенность) / None —
  шов «разбор не удался»;
- try_subject(subject, examples, state, phrase, relearned, budget) ->
  (текст, причина, уверенность) / None — шов «поиск не нашёл»;
  budget — глубокий поиск ночной смены (432, тексты — forge_text);
- remember / forget / restore — реестр data/forge.json.

Модуль — ветвь мышления над песочницей (как synthesis над поиском):
знает состояние, реестр не-умений и нейро-основу умений; ни про
консоль, ни про хранение путей он не знает.
"""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from ..system import files
from . import cantdo, forge_make, forge_search
from .forge_lang import is_branch  # развилка — форма программы (428)
from .state import AppState

# Гигиена потолка строк (ЭТАП 466): разбор просьбы вынесен
# в forge_parse.py (прецедент — forge_text этапа 432); переэкспорт
# держит прежние вызовы forge.parse без правок. Потолки разбора —
# там же (MAX_SUBJECT_WORDS / MIN_EXAMPLES / MAX_INPUT / MAX_OUTPUT).
from .forge_parse import (MAX_INPUT, MAX_OUTPUT, MIN_EXAMPLES,  # noqa: F401
                          MAX_SUBJECT_WORDS, parse)

MAX_PILLARS = 8         # опор поиска (этап 427: потолок назван)

_Example = Tuple[str, str]


def _already(subject: str, examples: List[_Example], state) -> bool:
    """Принятая способность воспроизводит новые примеры?"""
    module = state.sandbox.mounted_module(subject)
    if module is None:
        return False
    try:
        return all(module.render(given) == expected
                   for given, expected in examples)
    except Exception:  # чужой битый модуль — не «уже есть»
        return False


def _note_demand(subject: str, state, phrase: str) -> int:
    """Спрос реестра не-умений темой просьбы (та же валюта, что
    отказы синтеза); возвращает живой номер спроса."""
    asked = state.cantdo.note(cantdo.ask_subject(subject) or subject)
    if phrase:
        state.gaps.resolve(phrase)
    return asked


def _pillars(state: AppState, exclude: str) -> tuple:
    """Опоры поиска: принятые КУЗНИЧНЫЕ умения ((предмет, шаги), ...).

    ЭТАП 427 (бутстрап): песочница знает принятые способности; у
    кузничных модулей есть живые FORGE и STEPS (шаги общего языка).
    Опровергаемый предмет исключён (сам-не-опора); чужие (синтезные)
    модули честно пропускаются — их программа не шаги языка. Число
    опор — потолком MAX_PILLARS: каждая раздувает перебор, потолок
    назван числом (та же валюта, что BEAM). ЭТАП 434: поэлементная
    форма («каждый») — не цепочка, опорой перебора не становится
    (граница, равная «развилка — не опора» forge_composite.bind).
    """
    from .forge_each import is_each
    from .forge_filter import is_filter

    pillars = []
    for name in state.sandbox.subjects():
        if name == exclude:
            continue
        module = state.sandbox.mounted_module(name)
        steps = getattr(module, "STEPS", None)
        if not getattr(module, "FORGE", False) or not steps:
            continue  # синтезная способность — не опора языка
        if is_each(steps) or (isinstance(steps, list)
                              and steps and steps[0] == "каждый"):
            continue  # поэлементная форма — не опора (не цепочка)
        if is_filter(steps) or (isinstance(steps, list)
                                and steps and steps[0] == "фильтр"):
            continue  # форма фильтра — не опора (та же граница)
        if isinstance(steps, list) and steps and steps[0] == "знание":
            continue  # ЭТАП 462: форма знания — не опора (чтение
            # таблицы, а не работа строк — перебор её не меряет)
        pillars.append((name, tuple(steps)))
        if len(pillars) >= MAX_PILLARS:
            break
    return tuple(pillars)


def try_subject(subject: str, examples: List[_Example], state: AppState,
                phrase: str = "",
                relearned: bool = False,
                budget: Optional[Tuple[int, int]] = None
                ) -> Optional[Tuple[str, str, str]]:
    """Петля кузницы для разобранной просьбы: ответ / None.

    None — кузница бессильна (поиск не нашёл): прежний путь ответит
    своим отказом, поведение не меняется. Иначе — честные ответы:
    материал тонок / правды расходятся (просьба пары, та же валюта,
    что гейты синтеза) / НАШЛА — монтаж через песочницу (реестр,
    нейро-основа умений, летопись — та же петля, что у чертежей).
    Принятая способность, воспроизводящая новые примеры, — честное
    «уже есть»; опровергнутая — снятие ТОЛЬКО в точке смены найденным
    (правило этапа 414). ЭТАП 427: поиск опирается на ПРИНЯТЫЕ
    кузничные умения (бутстрап — язык растёт из опыта). ЭТАП 428:
    после провала плоского поиска — ВТОРАЯ попытка развилкой
    (forge_branch: условное исполнение; развилка — не подмена
    плоской правды, а её расширение: цепочка, найденная плоским
    поиском, была бы найдена им и раньше развилки).

    ЭТАП 429 (память поиска — tools/probe429_before.py, сцены A/D):
    быстрый путь молчания живёт В synthesis.reply ДО дверей синтеза
    (единый шов: прежняя точка после пустого syndoors делала вторую
    встречу СТОЛЬКО ЖЕ дорогой, сколько первую); try_subject только
    ЗАПИСЫВАЕТ молчания после провала поиска (не нашлось / пара /
    мало — материал копится для контура «язык растёт сам»,
    forge_memory.Store.silences) и снимает запись при монтаже
    (успех стирает молчание). Живая запись «ок» в памяти не бывает;
    запись слепа (язык вырос — отпечаток не тот) — поиск заново,
    прежнее «не нашлось» честно может найтись (граница-позитив
    сцены C: рост языка опорой жив, диагностика diag429_scene_c).

    ЭТАП 432 (ночная смена): budget = (глубина, ширина луча) —
    возврат к молчанию ГЛУБОКИМ поиском (те же гейты, тот же
    канон — растёт бюджет, не честность). Быстрый путь памяти
    молчит (возврат и есть пересмотр), неудача пишет ночную
    отметку mark_night БЕЗ роста спроса (asks — валюта живых
    встреч), монтаж — той же честной петлёй, что живая.
    """
    # Память поиска (этап 429): try_subject ЗАПИСЫВАЕТ молчания после
    # провала поиска и снимает при монтаже. ЭТАП 430 (рана-1 замера
    # probe430_before): быстрый путь ЧТЕНИЯ — единая точка в контуре
    # роста (forge_grow.fast_path): живёт ДО перебора и на прямой
    # дороге кузницы (этап 429 держал его только в synthesis.reply),
    # и на синтезной (synthesis.reply зовёт ту же точку). ЭТАП 432:
    # ночная смена (budget) читает память ДО возврата самой — и сама
    # пишет итог (быстрый путь ей не указ: повторный отказ из файла
    # отменил бы сам смысл возврата к молчанию).
    from . import forge_grow, forge_memory, forge_text

    if budget is None:  # живая дорога — побитово прежняя
        fast = forge_grow.fast_path(subject, examples, state)
        if fast is not None:
            return fast
    fingerprint = forge_grow.fingerprint(state.sandbox, state)
    memory = forge_memory.load(state.sandbox)
    if subject in state.sandbox.subjects():
        if _already(subject, examples, state):
            memory.clear(subject)  # говорящий предмет молчания не несёт
            return ("Способность «{}» у меня уже есть — я нашла её "
                    "раньше поиском на общем языке. Спросите «{}: {}» — "
                    "вычислю программой.".format(
                        subject, subject, examples[0][0]),
                    "кузница: способность уже принята ({})".format(subject),
                    "уверен")
        relearned = True  # опровергнута — смена только найденным (414)
    # ЭТАП 462 (фронт «единая петля роста», рана 2 замера 462):
    # форма «знание» — ПЕРВЫЙ поиск, до строкового: правда ЗНАНИЯ
    # главнее строкового совпадения (тот же принцип, что «точное
    # главнее угаданного» в порядке мышления). Иначе строковый
    # суррогат монтируется раньше знания — все четыре гейта
    # честности зелёные, потому что гейты судят по примерам, а
    # строковая и классовая правды НА ПРИМЕРАХ РАВНЫ; различить
    # их может только знание. Знание пусто/молчит — прежние
    # поиски работают побитово как были.
    from . import forge_knowledge

    know = forge_knowledge.find(subject, examples, state)
    if know is not None:
        status, payload = know
        if status == "пара":
            count, names = payload
            if budget is not None:
                memory.mark_night(subject, status, examples, fingerprint,
                                  truths=tuple(names))
                return None  # спор классов знания — пару даст человек
            asked = _note_demand(subject, state, phrase)
            memory.note(subject, status, examples, fingerprint,
                        truths=tuple(names))
            return forge_text.pair_text(subject, count, names, asked)
    else:
        # ЭТАП 466 (фронт «единая петля роста», шаг 3 части 15 —
        # «программы над глагольными связями»): форма «связь» —
        # ВТОРОЙ поиск знания, сразу после «знания» (классов),
        # до строкового: правда связей («кто дышит жабрами
        # из кот акула» = «акула») главнее строкового совпадения
        # тем же принципом, что знание классов 462. Таблица связей
        # — READ-ONLY читатель фактов «X R Y»; связи пусты/форма
        # молчит — прежние поиски работают побитово как были.
        from . import forge_relations

        link = forge_relations.find(subject, examples, state)
        if link is not None:
            status, payload = link
            if status == "пара":
                count, names = payload
                if budget is not None:
                    memory.mark_night(subject, status, examples,
                                      fingerprint, truths=tuple(names))
                    return None  # спор связей — пару даст человек
                asked = _note_demand(subject, state, phrase)
                memory.note(subject, status, examples, fingerprint,
                            truths=tuple(names))
                return forge_text.pair_text(subject, count, names, asked)
        else:
            # ЭТАП 468 (фронт «единая петля роста», шаг 4 части 15 —
            # «знание как тип в переборе»): ТРЕТЬЯ дорога знания —
            # перебор цепочек С ЖИВОЙ ТАБЛИЦЕЙ. Формы-декларации
            # (462/465/466) — чистые одношаговки («отбери слова
            # класса Y»); правда «отбор по классу + переворот/счёт»
            # (замер ДО — tools/probe468_before.py, все сцены
            # КРАСНЫЕ) требует КОМПОЗИЦИИ знания с языком: примитив
            # «отбор_класса» + любые шаги после него. Порядок —
            # тот же принцип, что 462: правда знания главнее
            # строкового суррогата (спор строковых правд на сцене Б
            # был ЛОЖНЫМ спором — жива третья, знаниевая). Таблица
            # пуста — вызов побитово прежний (knowledge=None).
            know_table = forge_knowledge.table(state)
            status, payload = forge_search.find(
                subject, examples, skills=_pillars(state, subject),
                budget=budget,
                knowledge=know_table or None)
    if status == "мало":
        if budget is not None:
            memory.mark_night(subject, status, examples, fingerprint)
            return None  # материал тонок — лечит только человек
        asked = _note_demand(subject, state, phrase)
        memory.note(subject, "мало", examples, fingerprint)
        return forge_text.thin_text(subject, asked)
    if status == "пара":
        count, names = payload
        if budget is not None:
            memory.mark_night(subject, status, examples, fingerprint,
                              truths=tuple(names))
            return None  # спор правд — различительную пару даст человек
        asked = _note_demand(subject, state, phrase)
        memory.note(subject, "пара", examples, fingerprint,
                    truths=tuple(names))
        return forge_text.pair_text(subject, count, names, asked)
    program = None
    if status == "ок":
        program = payload
    else:
        # ЭТАП 428: плоский поиск молчит — развилка (условное
        # исполнение). Гейты те же (свежая пара, различитель,
        # одиночная сторона — прецедент 413); отказ развилки не
        # подменяет прежний отказ синтеза (шов 426 жив).
        from . import forge_branch

        status, payload = forge_branch.find(
            subject, examples, skills=_pillars(state, subject),
            budget=budget)
        if status == "пара":
            count, names = payload
            if budget is not None:
                memory.mark_night(subject, status, examples, fingerprint,
                                  truths=tuple(names))
                return None  # спор сторон — пару даст человек
            asked = _note_demand(subject, state, phrase)
            memory.note(subject, "пара", examples, fingerprint,
                        truths=tuple(names))
            return forge_text.pair_text(subject, count, names, asked)
        if status == "ок":
            program = payload
    if program is None:
        # ЭТАП 434: цепочка и развилка молчат — ПОЭЛЕМЕНТНАЯ форма
        # «каждый» (третья попытка, тот же порядок: плоская правда
        # честнее развилки, развилка честнее формы — короткая
        # программа остаётся находкой прежних поисков). Форма ищет
        # внутренности ПО МАТЕРИАЛУ (элемент = часть ответа) тем же
        # механизмом (гейты, канон); монтируется своей сборкой.
        from . import forge_each

        status, payload = forge_each.find(
            subject, examples, skills=_pillars(state, subject),
            budget=budget)
        if status == "пара":
            count, names = payload
            if budget is not None:
                memory.mark_night(subject, status, examples, fingerprint,
                                  truths=tuple(names))
                return None  # спор внутренностей — пару даст человек
            asked = _note_demand(subject, state, phrase)
            memory.note(subject, "пара", examples, fingerprint,
                        truths=tuple(names))
            return forge_text.pair_text(subject, count, names, asked)
        if status == "ок":
            program = payload[0]
    if program is None:
        # ЭТАП 441: цепочка, развилка и «каждый» молчат — ЧЕТВЁРТАЯ
        # попытка, форма «фильтр» (отбор элементов по ВЫЧИСЛЕННОМУ
        # признаку: согласные -> счёт -> меньше k — невыразимо
        # плоскими фильтрами, которые сравнивают сам элемент).
        # Порядок прежний: плоская правда честнее развилки, развилка
        # честнее «каждого», «каждый» — фильтра (короткая программа
        # остаётся находкой прежних поисков); «пара» — та же валюта
        # просьбы различительной пары (гейт 431).
        from . import forge_filter

        status, payload = forge_filter.find(
            subject, examples, skills=_pillars(state, subject),
            budget=budget)
        if status == "пара":
            count, names = payload
            if budget is not None:
                memory.mark_night(subject, status, examples, fingerprint,
                                  truths=tuple(names))
                return None  # спор правд фильтра — пару даст человек
            asked = _note_demand(subject, state, phrase)
            memory.note(subject, "пара", examples, fingerprint,
                        truths=tuple(names))
            return forge_text.pair_text(subject, count, names, asked)
        if status == "ок":
            program = payload[0]
    if program is None:
        # ЭТАП 473 (шаг 5 части 15 — ПРОГРАММЫ, ПИШУЩИЕ ЗНАНИЕ):
        # ПЯТАЯ дорога — ГИПОТЕЗА КЛАССА ИЗ МАТЕРИАЛА. Строковые
        # правды молчат, а ответ — подсписок входа: правда — отбор
        # по неизвестному классу; кузница ВЫВОДИТ класс из примеров
        # и САМА пишет знание. ПОСЛЕ строк (выведенный слабее
        # строки), ДО мета-поиска ночи; гейты — forge_hypo.
        from . import forge_hypo

        hypo = forge_hypo.find(subject, examples, state)
        if hypo is not None:
            program = hypo[1]  # («гипотеза», (класс, члены))
    if program is None and budget is not None:
        # ЭТАП 435 (шаг 5б задачи «генеральный синтез» — мета-поиск
        # недостающего куска): цепочка, развилка и «каждый» молчат
        # даже ночным бюджетом — ночь собирает правду ИЗ КУСКОВ
        # (forge_meta: префикс + дыра + суффикс, каждый кусок
        # мельче ночного потолка, целое — глубже его; замер раны
        # ДО кода — tools/probe435_before.py: правда шестью шагами
        # живых примитивов невыразима глубине 5, хотя каждый шаг —
        # примитив языка). Живой путь не зовётся вовсе (побитово
        # прежний); «пара» кусков — та же валюта просьбы
        # различительной пары (правило этапа 405: собрать из
        # имеющихся ДО добавления нового — прежде его исполнял
        # человек, теперь ночь).
        from . import forge_meta

        status, payload = forge_meta.find(
            subject, examples, skills=_pillars(state, subject))
        if status == "пара":
            count, names = payload
            memory.mark_night(subject, status, examples, fingerprint,
                              truths=tuple(names))
            return None  # спор кусков — различительную пару даст человек
        if status == "ок":
            program = payload
    if program is None:
        if budget is not None:
            memory.mark_night(subject, "не нашлось", examples,
                              fingerprint)
            return None  # глубокая правда не выразилась — отметка ночи
        memory.note(subject, "не нашлось", examples, fingerprint)
        return None
    if relearned:
        state.sandbox.unmake(subject)
        forget(state, subject)
        from . import synregistry  # опровергнутая запись синтеза тоже
        synregistry.forget(state, subject)
    from . import forge_lang  # форма программы: цепочка, развилка, каждый, фильтр
    from .forge_each import is_each
    from .forge_filter import is_filter
    from . import forge_hypo  # ЭТАП 473: гипотеза класса из материала
    # ЭТАП 473: гипотеза монтируется ФОРМОЙ «знание» (монтаж один,
    # реестр один). Посадка тройками «вывод» — ДО сборки: снимок
    # чертежа и экран иммунитета видят ЖИВУЮ таблицу с гипотезой;
    # монтаж не встал — откат (rollback), память не отравлена.
    hypo_program = None
    planted: List[str] = []
    if forge_hypo.is_hypothesis(program):
        hypo_program = program
        planted = forge_hypo.plant(hypo_program, state)
        program = forge_hypo.knowledge_program(program)
    if is_each(program):
        built = forge_make.build_each(subject, program, examples)
    elif is_filter(program):
        built = forge_make.build_filter(subject, program, examples)
    elif forge_knowledge.is_knowledge(program):
        # ЭТАП 462: форма «знание» собирается со своей живой
        # таблицей (знание — второй аргумент render/forge_apply).
        built = forge_knowledge.build_knowledge(
            subject, program, examples, forge_knowledge.table(state))
    elif forge_relations.is_relation(program):
        # ЭТАП 466: форма «связь» собирается со своей живой таблицей
        # связей (таблица — второй аргумент render/forge_apply).
        built = forge_relations.build_relation(
            subject, program, examples, forge_relations.table(state))
    elif forge_lang.is_branch(program):
        built = (forge_make.build_branch(subject, program, examples))
    else:
        # ЭТАП 468 (знание как тип в переборе): программа несёт
        # знание-шаг («отбор_класса») — модуль собирается со СВОИМ
        # снимком знания (слова примеров, та же валюта, что форма
        # 462) и флагом KNOWLEDGE: дверь применения (synapply)
        # передаёт живую таблицу — модуль самодостаточен и живьём
        # честен одновременно. Без знание-шагов сборка побитово
        # прежняя (knowledge=None).
        if any(name == "отбор_класса" for name, _c in program):
            built = forge_make.build(
                subject, program, examples,
                knowledge=forge_knowledge.table(state))
        else:
            built = (forge_make.build(subject, program, examples))
    made = state.sandbox.make(built, state)
    if made is None:
        forge_hypo.rollback(planted, state)  # гипотеза не встала
        return ("Я нашла программу для «{}» на общем языке, но мои "
                "проверки на ней не стали зелёными — не принимаю её "
                "в себя: способность с красными проверками была бы "
                "выдумкой о себе.".format(subject),
                "кузница: найденная программа не прошла проверки",
                "не уверен")
    memory.clear(subject)  # монтаж стирает молчание — предмет говорящий
    _module, green, _fresh = made
    remember(state, subject, program, examples)
    from . import embedskill  # слова способности кормят нейро-основа
    embedskill.hear_skill(state, subject, examples)
    # ЭТАП 430 (контур «язык растёт сам» — рана-3 замера): монтаж —
    # событие роста ЯЗЫКА (новая опора в луче поиска): живые молчания
    # прежнего отпечатка слепнут, выросший язык может их раскрыть.
    # grew возвращает их поиск (нашлась — монтаж честным текстом,
    # не нашлась — запись новым отпечатком); строки возврата
    # дописываются к ответу монтажа — человек видит работу контура.
    from . import forge_grow

    revisits = forge_grow.revisits(subject, state)
    grown_answers = forge_grow.grew(subject, examples, state)
    # ЭТАП 473: гипотеза помечена честно (вывод, не факт)
    if hypo_program is not None:
        mount = forge_text.hypo_text(subject, hypo_program, examples,
                                     green)
    elif relearned:
        mount = forge_text.relearn_text(subject, program, examples,
                                        green)
    else:
        mount = forge_text.mount_text(subject, program, examples, green)
    return forge_text.with_grown(mount, revisits, grown_answers)


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Шов «разбор синтеза не удался»: ответ / None.

    Фраза — не просьба с примерами кузницы (нет двоеточия с парами) —
    None, мышление идёт прежним порядком. Прежде такие батареи
    (числа, списки) умирали запасным ответом — замер пробы ДО кода.
    """
    parsed = parse(phrase)
    if parsed is None:
        return None
    subject, examples = parsed
    return try_subject(subject, examples, state, phrase)


# Реестр вынесен гигиеной потолка (этап 434): прежние вызовы
# forge.remember / forge.forget / forge.restore работают без правок.
from .forge_registry import forget, remember, restore  # noqa: E402,F401
