# -*- coding: utf-8 -*-
"""Семейный гейт синтеза: одиночка и двойник бутстрапа (этап 420).

Гигиена потолка 500 строк (прецедент — syndeep из syngate
этапа 415, synpreds из synbricks этапа 419): syngate.py после
правок ран 420-А/Б упёрся в 570 строк — семейный гейт честности
переехал СЮДА целиком (кирпичики не менялись: код тот же,
шапки и стыки прежние).

Живые пробы ДО кода — tools/probe420_before.py (хвост,
сессия 212) и tools/probe420b_before.py (замер по КОДУ: двери
находят семейную ложь, гейты 399/409 молчат — рана 420-А);
широкий прогон 309–324 — tools/probe420c_sweep.py (37 падений
замороженных батарей: тождества, бутстрап- и семейные
двойники — рана 420-Б).

Кирпичики модуля (по методике: вход, выход, функция):

- _boot_twin(program, work, vocab) -> правда ли программа
  с бутстрап-именем — ТА ЖЕ работа, что семейная точка
  (развёртка flatten на зонде PROBE, класс Б раны 420-Б);
- family_candidates(subject, examples) -> имена семейных
  кандидатов РАБОТЫ батареи, двойники одной
  работы склеены (зона — входы батареи, замер 319-А);
- family_clash(subject, examples, program, state, phrase) ->
  (текст, причина, уверенность) / None: семейных правд >= 2 —
  честная просьба пары-различителя (рана 420-А).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from agi.core.state import AppState

# ---- ЭТАП 420: двойник бутстрапа (класс Б раны 420-Б) ----


def _boot_twin(program, work, vocab=None) -> bool:
    """Правда ли программа с бутстрап-именем — та же работа, что
    семейная точка (сравнение развёртки на зонде PROBE, этап 420).

    Развёртка flatten пишет бутстрап-имена их программами —
    сравнение честно РАБОТОЙ (валюта фильтра (5) этапа 418):
    равны на всём зонде, где оба применимы, и зона композиции
    не шире зоны семьи — запись одна, гейт молчит. Любое
    расхождение или своя жизнь вне семьи — две правды, гейт
    прежний. Развёртка неизвестна (None) — не двойник: работа
    не доказана, гейт честно спрашивает пару. Словарь развёртки —
    расширенный (врождённые + бутстрап, vocabulary состояния):
    бутстрап-имя живёт только в нём.
    """
    from . import synthesis, syndeep

    bricks = synthesis.BRICKS
    if vocab is not None:
        merged = dict(bricks)
        merged.update({k: v for k, v in vocab.items()
                       if k not in bricks})
        bricks = merged
    # Семейные имена развёртки («повтор 3») решает резолвер семей:
    # ParamDict (synbricks) поднимает их по __missing__ — тот же
    # словарь, что у применения, без единой новой двери.
    from .synbricks import ParamDict

    if not isinstance(bricks, ParamDict):
        bricks = ParamDict(bricks)
    flat = synthesis.flatten(program, bricks)
    if flat is None or not flat:
        return False
    for probe in syndeep.PROBE:
        mine = work(probe)
        twin = synthesis._apply(flat, probe, bricks)
        if mine is None and twin is None:
            continue
        if mine is not None and twin is not None:
            if mine != twin:
                return False  # работы разошлись — честные две правды
            continue
        if mine is None and twin is not None:
            return False  # композиция живёт вне семьи — вторая правда
    return True


# ---- ЭТАП 420: гейт СЕМЕЙНОЙ ОДИНОЧКИ (рана 420-А) ----


def family_candidates(subject: str, examples: List[Tuple[str, str]]
                      ) -> List[str]:
    """Семейные кандидаты РАБОТЫ батареи: имена (двойники склеены).

    Замер раны 420-А (tools/probe420_before.py, хвост): батарея
    «посчитай слова длиннее трёх букв: дом кот бегемот = 1,
    а бб = 0, еж далеко = 1» — врождённых кандидатов НОЛЬ, гейт
    399 молчал, дверь семей монтировала «сколько букв д»,
    а букв-кандидатов ДВЕ («д» и «к» — подгонка многозначна),
    применение врало живым оборотом («кот далеко море лес» ->
    «1» при правде «2»). Семейная подгонка при пустом врождённом
    списке — тоже ДОГАДКА (многозначность параметра), и её честно
    судить числом кандидатов РАБОТЫ, как гейт 399 судит врождённых.

    Двойники одной работы склеиваются сравнением на ЗОНЕ БАТАРЕИ
    (входы примеров, слова входов — та же валюта, что граница
    «синонимы работы» этапа 409: «сколько букв о» и «карта слово
    сколько букв о пробел» на однословной батарее — одна работа;
    их спор на многословных входах — вопрос ДРУГОЙ просьбы,
    не различитель ЭТОЙ). Расхождение на зоне батареи — честные
    кандидаты. Порядок — алфавит имён (детерминизм).
    """
    from . import synfamilies

    def _battery_zone(examples):
        """Зона батареи: входы примеров и их слова (без ответов).

        Слова ОТВЕТОВ — не материал различителя ЭТОЙ просьбы
        (замер 319-А: «повтор 3» и «карта слово повтор 3 дефис»
        равны на входах, спорят лишь на многословных ответах —
        вопрос ДРУГОЙ просьбы).
        """
        zone = []
        for given, _expected in examples:
            zone.append(given)
            zone.extend(given.split())
        return zone

    zone = _battery_zone(examples)
    # СЛОВА зоны — отдельный материал сверки (замер раны 421: именно
    # слова разводят честные семьи «д»/«к» и топят фантомы «голова N»).
    zone_words = [part for given, _expected in examples
                  for part in given.split()]
    fitted: List[str] = []
    works: List = []
    # ЭТАП 424 (сессия 221, рана 421-«убери пробелы»): двойник
    # ВРОЖДЁННОГО АТОМА. Склейка семей молчала против других СЕМЕЙ
    # — «конвейер слово голова N слитно» (N = числу слов входов
    # батареи) проходил батарею «убери пробелы» наравне с атомом
    # «склейка», а различитель лишь поднимал N — ВЕЧНАЯ ПАРА
    # (класс 418: различителя НЕ СУЩЕСТВУЕТ на зоне батареи —
    # работы равны на ВСЕХ входах батареи, спор лишь на ВНЕШНИХ
    # длинных входах — вопрос ДРУГОЙ просьбы).
    # Лечение: семейная работа, равная на ВХОДАХ батареи работе
    # ВРОЖДЁННОГО атома (атом обязан проходить батарею сам —
    # иначе он не истина батареи), — двойник записи; врождённый
    # атом главнее (перебор берёт его уровнем 1), семья — фантом
    # записи. Зона сверки с атомом — САМИ ВХОДЫ (не их слова:
    # слова — материал ДРУГИХ просьб; замер раны: «склейка»
    # молчит на одиночном слове «дом» из зоны, «голова 2» на
    # нём тождественна — ложное расхождение, двойник не склеился).
    from agi.core.synbricks import BRICKS

    for name in sorted(BRICKS):
        atom = BRICKS[name][0]
        if not all(atom(given) == expected
                   for given, expected in examples):
            continue  # атом не проходит батарею — не истина батареи
        if not any(atom(given) != given for given, _ in examples):
            continue  # тождество на батарее — не работа (правило 338)
        works.append(atom)  # атом — истина записи; семьи сверяются с ним
    for family in synfamilies.FAMILIES:
        module = synfamilies._family(family)
        # ЭТАП 420: fit_all — ПОЛНЫЙ список подгонок семьи (рана
        # 420-А: synparam.fit брал первую букву по алфавиту, а их
        # ДВЕ); у семьи без fit_all — одна точка fit (порядок
        # реестра, детерминизм прежний).
        asker = getattr(module, "fit_all", None)
        if asker is None:
            asker_subject = getattr(module, "fit_subject", None)
            single = asker_subject(subject, examples) \
                if asker_subject is not None else module.fit(examples)
            points = [single] if single is not None else []
        else:
            points = asker(examples)
        for found in points:
            if found is None or found in fitted:
                continue
            work = synfamilies.entry(found)[0]
            if not all(work(given) == expected
                       for given, expected in examples):
                continue  # записи нет — работа батарею не проходит
            twin = False
            for other in works:
                same = True
                for probe in zone:
                    mine, theirs = work(probe), other(probe)
                    if mine is None and theirs is None:
                        continue
                    if mine is not None and theirs is not None:
                        if mine != theirs:
                            same = False
                            break
                    else:
                        same = False
                        break
                if same:
                    twin = True
                    break
            if twin:
                continue  # двойник уже принятой работы — не вторая правда
            # ДВОЙНИК ВРОЖДЁННОГО АТОМА (рана 421, сессия 221) —
            # три условия по МАТЕРИАЛУ зоны (входы + слова), не
            # логике:
            # (1) работа равна атома на ВХОДАХ батареи;
            # (2) на СЛОВАХ зоны работы не расходятся там, где
            #     ОБЕ живы («сколько букв д»/«к» расходятся на
            #     «дом»: 1 против 0 — честные ДВЕ правды раны
            #     420-А, гейт обязан их обе звать);
            # (3) кандидат НЕ РАБОТАЕТ (тождество — не работа,
            #     правило 338) на словах там, где атом молчит:
            #     «конвейер слово голова N слитно» на словах
            #     тождественен — работы НЕТ, а на входах батареи
            #     он равен «склейке» ПОДНИМАЕМОСТЬЮ N — различитель
            #     длиннее лишь рождает «голову N+1», ВЕЧНАЯ ПАРА
            #     класса 418; наоборот, работа на чужой зоне —
            #     честная своя жизнь (критерий 419), не двойник.
            # Все три — запись одной работы; атом главнее уровнем
            # 1, семья — фантом записи.
            twin_atom = False
            for other in works:
                if not all(work(given) == other(given)
                           for given, _ in examples):
                    continue  # (1) нарушено — не двойник
                if any(work(word) is not None and other(word) is not None
                       and work(word) != other(word)
                       for word in zone_words):
                    continue  # (2) нарушено — честный спор на словах
                if any(work(word) is not None and work(word) != word
                       and other(word) is None
                       for word in zone_words):
                    continue  # (3) нарушено — своя жизнь вне атома
                twin_atom = True
                break
            if twin_atom:
                continue
            fitted.append(found)
            works.append(work)
    return fitted


def family_clash(subject: str, examples: List[Tuple[str, str]],
                 program, state: AppState, phrase: str
                 ) -> Optional[Tuple[str, str, str]]:
    """Гейт семейной одиночки: семейных правд >= 2 — просьба пары / None.

    ЭТАП 420 (рана 420-А; замер ДО кода — tools/probe420_before.py
    и probe420b_before.py, сцены А/Б/Д): двери нашли СЕМЕЙНУЮ точку
    (или композицию с семейным кирпичом) при пустом врождённом
    списке — гейты 399/409/413/418 молчали (гейт 409 видит лишь
    «программа == семейная точка»: правда одна), а семейная
    подгонка многозначна («сколько букв д» и «сколько букв к»
    проходят батарею раны). None — семейная правда одна (или
    программа не семейная): монтаж прежний. Ответ — честная
    просьба пары-различителя той же валютой, что гейт 399
    (спрос копится темой cantdo, фраза закрывается gaps.resolve).

    Стык: synthesis.reply зовёт ПОСЛЕ clash 409 — только когда
    программа содержит семейный кирпич (остальные пути гейтами
    закрыты). Честные семьи не умирают: различитель даёт человек
    (замер probe420b, сцена В: «сколько букв о: молоко = 3,
    дорога = 2, оса = 1» — правда одна, монтаж без вопросов).
    """
    from . import synfamilies

    if program is None or not examples:
        return None
    if not synfamilies.contains(program):
        return None  # программа не семейная — нечего судить
    found = family_candidates(subject, examples)
    if len(found) < 2:
        return None  # семейная правда одна — монтаж прежний
    from agi.core import cantdo

    asked = state.cantdo.note(cantdo.ask_subject(subject) or subject)
    state.gaps.resolve(phrase)
    return ("Ваши примеры подходят {} моим правдам сразу ({}). "
            "Одна из них — совпадение, не смысл. Дайте ещё одну "
            "пару «вход = ответ» в ту же просьбу — где правды "
            "расходятся (например, «{}: {} = ?») — и я выберу "
            "единственную.".format(
                len(found), ", ".join(found), subject, examples[0][0]),
            "синтез: гейт семейной одиночки — правд {} ({})".format(
                len(found), ", ".join(found)),
            "не уверен")
