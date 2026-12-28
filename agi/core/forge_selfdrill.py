# -*- coding: utf-8 -*-
"""Самодрил: ночная практика сама задаёт вопросы из живого знания (этап 467).

Фронт «ЕДИНАЯ ПЕТЛЯ РОСТА» (часть 15 «Глобальных планов», остаток
шага 6 — «ночная самопрактика»; замер раны ДО кода — tools/
probe467_before.py, сцены Б/В КРАСНЫЕ).

КОРНЕВАЯ РАНА: петля «знать -> выучить» РЕАКТИВНА ПО ВХОДУ.
Самоучитель (этапы 463/465/466) умеет отвечать вопрос-выбор
перебором живой таблицы знания и писать самопары в корм — но
ВХОДОМ петли была ТОЛЬКО живая реплика человека («какие X из
A B C»). Между встречами ночная смена перебирала ПРОШЛЫЕ
молчания (реактивность к прошлому), а ЖИВОЕ знание, из которого
можно родить НОВЫЕ вопросы, не использовалось вовсе: тема «какие
X из …» не смонтирована, спроса по ней не было — способность
не родится никогда, сколько бы знания ни накопилось. Требование
цели 6 (саморазвитие без человека) для органа роста оставалось
линейным живому спросу; замер ДО это доказал живым оборотом
(сцена Б: знание живо, ночь молчит, способностей 0).

ЛЕЧЕНИЕ — САМОДРИЛ, три кирпичика одного контура (та же валюта,
что самоучитель: знание READ-ONLY, корм одной записью, монтаж —
одной петлёй):

1. subjects(state) — темы для практики: по живой таблице знания
   (классы: «какие X из» / «кто X из») и таблице связей
   («кто R Y из») — ТОЛЬКО несмонтированные темы (subjects
   песочницы — ученик вырос, практика на выученном мертва) и
   темы без живого корма (pairs_of пуст: живой спрос копит
   материал сам — ночное дублирование не соревнуется с ним).
   Потолок DRILL_SUBJECTS назван числом (средний ПК —
   требование 12).
2. materials(theme, state) — СВОИ материалы темы: слова живой
   таблицы (и члены темы, и чужие — отбор обязан различать,
   а не подтверждать), ответ — перебором той же таблицы
   (те же кирпичики, что самоучитель: answer_of/answer_link —
   без дублирования логики). Потолок DRILL_PAIRS пар на тему:
   минимум для монтажа + запас различителя.
3. practice(state) — смена самопрактики: темы -> материалы ->
   САМОПАРЫ в склад живого корма (note_pair selftaught=True —
   валюта одна на всех: гейты кузницы не ведают, кто дал пару)
   -> попытка forge_feed.attempt (петля forge.try_subject:
   четыре гейта честности, монтаж, реестр, летопись — путь
   один на всех). ЧЕСТНЫЙ БАННЕР: сколько тем практикала,
   сколько смонтировано; None — новостей нет (тем нет).

Честность контура (одна валюта со всей петлёй роста):

- самодрил НЕ обходит гейты: монтаж только через try_subject
  (точность, свежая пара, различитель, «тождество — не работа»);
- темы только из ЖИВОГО знания (таблицы вычисляются, READ-ONLY):
  выдуманных тем ночь не учится — без знания практики нет;
- смонтированная тема и тема с живым кормом пропускаются
  (одна точка subjects: ученик вырос / спрос жив);
- самопары перезаписываются правкой человека (последняя правда
  главнее — правило склада), переживают перезапуск (forge_feed);
- спрос живых встреч (asks) от практики НЕ растёт: ночь не
  поднимает себе цену (та же валюта, что mark_night);
- потолки названы числами: DRILL_SUBJECTS тем, DRILL_PAIRS пар,
  DRILL_SECONDS стены — средний ПК, запуск двойным кликом
  (требование 12; прецедент — NIGHT_MAX/NIGHT_SECONDS).

АРХИТЕКТУРНЫЙ СМЫСЛ (почему это корень, а не симптом): впервые
ВХОД петли роста рождается из СОБСТВЕННОГО знания системы —
«чему учиться» выводится из карты живого знания (темы, где
знание есть, а способности нет), «на чём учиться» — из слов
той же карты. Петля «знать -> выучить -> применять» замыкается
без человека ЦЕЛИКОМ: между встречами растут НОВЫЕ способности,
а не только переработка прошлых молчаний. Дальше фронту нужно
только расти вширь (шаг 4: знание в цепочках; шаг 5: программы
пишут знание; шаг 7: кандидат-правки исходников).

Кирпичики модуля (по методике: вход, выход, функция):

- subjects(state) -> [(тема, вид)] — несмонтированные темы
  живого знания без живого корма (потолок DRILL_SUBJECTS);
- materials(theme, kind, state) -> [(материал, ответ), ...] —
  материалы темы из слов таблицы (потолок DRILL_PAIRS);
- practice(state) -> str / None — смена: самопары + попытка
  кузницы + честный баннер.

Модуль — ночная ветвь роста над знанием и кормом: знает таблицы
(через state, READ-ONLY), склад корма и песочницу; ни про
консоль, ни про хранение путей не знает. Зовётся ночной сменой
(forge_night.practice — ПОСЛЕ глубокого поиска и сеятеля).
"""
from __future__ import annotations

import time
from typing import List, Optional, Tuple

# Потолки смены самопрактики (средний ПК — требование 12):
# тем за смену, пар на тему, секунд стены. Прецедент —
# NIGHT_MAX/NIGHT_SECONDS ночной смены: честная работа —
# не ночная гонка на тысячи поисков.
DRILL_SUBJECTS = 6    # тем за смену (классы и связи вместе)
DRILL_PAIRS = 4        # самопар на тему (монтаж + различитель)
DRILL_SECONDS = 10.0   # стена смены самопрактики, секунд

# Вид темы для materials: прямой/обратный отбор по классу
# («какие X из» — голова 463, «кто X из» — голова 465) или
# отбор по связи («кто R Y из» — 466). Тема — ТЕ ЖЕ слова,
# какими способность будет спрашиваться применением (одна
# валюта с synapply/forge_selfteach).
_Kind = str
_Subject = Tuple[str, _Kind]


def subjects(state) -> List[_Subject]:
    """Темы самопрактики: (тема, вид) из живого знания / [].

    Источник — живые таблицы знания и связей (READ-ONLY): классы
    дают темы «какие X из» (голова 463) и «кто X из» (голова 465),
    связи — «кто R Y из» (466). Тема пропускается, если:
    - смонтирована в песочнице (ученик вырос — практика мертва);
    - имеет живой корм (pairs_of не пуст: спрос копит материал
      сам, ночное дублирование не соревнуется с живым).
    Порядок детерминирован: алфавит тем (смена повторяема).
    Потолок DRILL_SUBJECTS — та же валюта, что NIGHT_MAX.
    """
    from . import forge_knowledge, forge_relations, forge_selfteach

    out: List[_Subject] = []
    knowledge = forge_knowledge.table(state)
    # Классы: две головы одной правды (прямой отбор 463 — «какие»,
    # обратный 465 — «кто»), тема — слова, какими спрашивается.
    for klass in sorted(set(knowledge.values())):
        for head in (forge_selfteach.ASK_WORD, "кто"):
            theme = "{} {} из".format(head, klass)
            if _fresh(theme, state):
                out.append((theme, "класс"))
    # Связи: «кто R Y из» — слова связи и значения живой таблицы.
    relations = forge_relations.table(state)
    for relation in sorted(relations):
        for value in sorted(relations[relation]):
            theme = "кто {} из".format(" ".join(relation + (value,)))
            if _fresh(theme, state):
                out.append((theme, "связь"))
    out.sort(key=lambda one: one[0])
    return out[:DRILL_SUBJECTS]


def _fresh(theme: str, state) -> bool:
    """Тема достойна практики: не смонтирована, корма нет."""
    if theme in state.sandbox.subjects():
        return False  # ученик вырос — практика на выученном мертва
    if state.forgefeed.pairs_of(theme):
        return False  # живой спрос копит материал сам
    return True


def materials(theme: str, kind: _Kind,
              state) -> List[Tuple[str, str]]:
    """Материалы темы: (материал, ответ) из слов таблицы / [].

    Материал — 2–4 слова живой таблицы: и слова темы (члены
    класса / субъекты связи — остаются в ответе), и чужие
    (выбрасываются: отбор обязан РАЗЛИЧАТЬ, а не подтверждать —
    та же честность, что гейт различителя). Ответ — перебором
    той же таблицы (кирпичики самоучителя answer_of/answer_link:
    одна логика для живого вопроса и ночной практики). Пары без
    ответа не пишутся (пустой отбор — не материал). Потолок
    DRILL_PAIRS — монтаж (MIN_EXAMPLES) + запас различителя.
    """
    from . import forge_knowledge, forge_selfteach

    out: List[Tuple[str, str]] = []
    words = normalized_words(theme, kind, state)
    if not words:
        return out
    members = [word for word in words
                if _answer_of(theme, kind, word, state) is not None]
    strangers = [word for word in words if word not in members]
    if not members or not strangers:
        # Без различителя практика подгоняла бы гейт: материал,
        # где всё проходит (или ничего), — не различение.
        return out
    # Чередование: каждый материал — 1–2 члена и 1–2 чужих
    # (порядок материала НЕ тема — ответы разные, входы разные).
    mixes = _mixes(members, strangers)
    for material in mixes[:DRILL_PAIRS]:
        answer = _answer_of(theme, kind, material, state)
        if answer:
            out.append((material, answer))
    return out


def normalized_words(theme: str, kind: _Kind,
                     state) -> List[str]:
    """Слова живой таблицы темы: члены и чужие / [].

    Класс: слова таблицы знания, чей класс — искомый (члены),
    плюс слова ДРУГИХ классов (чужие). Связь: субъекты связи
    со значением темы (члены) плюс субъекты с ДРУГИМ значением
    той же связи или слова классов (чужие). Пустой список —
    практика темы невозможна (недостаточно знания).
    """
    from . import forge_knowledge, forge_relations

    if kind == "класс":
        klass = theme.split()[1]  # «какие X из» / «кто X из»
        knowledge = forge_knowledge.table(state)
        members = [word for word, one in sorted(knowledge.items())
                   if one == klass]
        strangers = [word for word, one in sorted(knowledge.items())
                     if one != klass]
        return members + strangers
    if kind == "связь":
        # «кто R Y из»: слова между «кто» и «из» — связь + значение.
        query = tuple(theme.split()[1:-1])
        relations = forge_relations.table(state)
        table = relations.get(query[:len(query) - 0])
        members = []
        strangers = []
        for relation, values in sorted(relations.items()):
            for value, owners in sorted(values.items()):
                for owner in owners:
                    if value == query[-1] and relation == query[:-1]:
                        members.append(owner)
                    else:
                        strangers.append(owner)
        seen = set()
        words = []
        for word in members + strangers:
            if word not in seen:
                seen.add(word)
                words.append(word)
        return words
    return []


def _mixes(members: List[str], strangers: List[str]) -> List[str]:
    """Материалы различителя: члены и чужие, без повторов входов.

    Каждый материал — комбинация «чужой + член» в порядке слов
    (входы разные, ответы разные: гейт «тождество — не работа»
    честен). Порядок детерминирован (смена повторяема).

    ЭТАП 468 (рана окна 468, сцена З; скрыта материалом 467 —
    там чужой ОДИН): порядок «все пары первого члена, потом
    второго» резался потолком DRILL_PAIRS — первые пары давали
    ОДИН ответ, гейт материала умирал «мало» на живом
    различителе (два члена, два чужих — ночь молчала). Лечение:
    ЧУЖОЙ — внешний цикл, ЧЛЕНЫ чередуются внутри: первые пары
    покрывают РАЗНЫХ членов. Для одного чужого порядок побитово
    прежний (окно 467 живо без правок).
    """
    out: List[str] = []
    for stranger in strangers:
        for member in members:
            out.append("{} {}".format(stranger, member))
            out.append("{} {}".format(member, stranger))
    return out


def _answer_of(theme: str, kind: _Kind, material: str,
               state) -> Optional[str]:
    """Ответ материала перебором живой таблицы (логика одна)."""
    from . import forge_selfteach

    words = theme.split()
    if kind == "класс":
        klass = words[1]
        return forge_selfteach.answer_of(klass, material, state)
    if kind == "связь":
        query = tuple(words[1:-1])  # связь + значение (без «кто»/«из»)
        return forge_selfteach.answer_link(query, material, state)
    return None


def practice(state) -> Optional[str]:
    """Смена самопрактики: самопары -> попытка кузницы / баннер.

    Темы (subjects) -> материалы (materials) -> САМОПАРЫ в склад
    живого корма (note_pair selftaught=True — валюта одна на всех)
    -> forge_feed.attempt: та же петля try_subject, те же четыре
    гейта (гейты не ведают, кто дал пару). Смонтированная тема
    очищает корм той же валютой (говорящий предмет корма не
    несёт — attempt чистит сам). Баннер честен: темы, монтаж;
    None — новостей нет (тем нет: всё смонтировано или корм жив).
    Стена DRILL_SECONDS — средний ПК (требование 12).
    """
    from . import forge_feed

    started = time.monotonic()
    drilled = 0
    mounted = []
    themes = subjects(state)
    for theme, kind in themes:
        if time.monotonic() - started > DRILL_SECONDS:
            break  # стена смены: практика честно уходит спать
        pairs = materials(theme, kind, state)
        if len(pairs) < 2:
            continue  # материала нет — тема не практикается
        drilled += 1
        for material, answer in pairs:
            state.forgefeed.note_pair(
                theme, material, answer, selftaught=True)
        # Попытка кузницы — той же петлёй, что живой оборот:
        # гейты честности решают, принимать ли ночной материал.
        forge_feed.attempt(state)
        if theme in state.sandbox.subjects():
            mounted.append(theme)
    if not drilled:
        return None  # новостей нет: тем нет, баннер молчит
    if not mounted:
        return ("Пока вас не было: я сама потренировалась на своём "
                "знании — выбрала {} тем, где знание живо, а умения "
                "нет; кузница пока не приняла ни одной (гейты честны)."
                .format(drilled))
    if len(mounted) == 1:
        return ("Пока вас не было: я сама потренировалась на своём "
                "знании и НАШЛА умение «{}» — спросите, например "
                "«{}: …» — отвечу выученным.".format(
                    mounted[0], mounted[0]))
    return ("Пока вас не было: я сама потренировалась на своём знании "
            "— {} тем, и НАШЛА умения: {}.".format(
                drilled, ", ".join("«{}»".format(one)
                                   for one in mounted)))
