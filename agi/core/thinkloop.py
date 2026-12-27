# -*- coding: utf-8 -*-
"""Петля мысли: итеративное мышление над вопросами выбора (этап 459+461).

АКТ 1 критического анализа сессии 252 (Наработки/СЕССИЯ_252/
РАЗМЫШЛЕНИЯ_АКТ1.md): мышление — ОДИН проход по конвейеру ветвей
(skillreg.answer: перебор до первой ответившей). Ни одна ветвь не
держит КАНДИДАТОВ в рабочей памяти и не проверяет каждого ОТДЕЛЬНОЙ
мыслью. ЭТАП 459 закрыл первую рану (стороны в голове: «кот или
акула дышит жабрами»), ЭТАП 461 — вторую (альтернативы в хвосте:
«кто дышит жабрами или лёгкими»; замер ДО кода — tools/
probe461_before.py, сцены А/В КРАСНЫЕ: вопрос падал в дорогу
мнений — «Услышал ваше мнение: «кто дышит жабрами или — лёгкими»»,
знание в памяти не доставалось перебором).

Лечение — вторая форма той же петли (не новое мышление):
- РАЗБОР ГЛАВЫ: вопрос выбора узнаётся формой «X или Y хвост»
  («или» ВТОРОЕ слово) ИЛИ формой «вопрошающее R A или B» —
  вопросное слово (roleparse.QUESTION_WORDS) ПЕРВОЕ, в хвосте
  есть «или»: альтернативы — ВСЕ куски между «или»;
- РАБОЧАЯ ПАМЯТЬ ОБОРОТА: ячейки-кандидаты [(альтернатива,
  найдено-ли)] — живут в ОЗУ ОДНОГО ответа, не пишутся ни в
  память, ни в файлы: гипотеза — не знание, пока не проверена;
- ШАГ ПРОВЕРКИ — READ-ONLY: для альтернативы строится проверочный
  вопрос «вопрошающее R A» и ЧИТАЕТСЯ знание напрямую
  (relquestion._reverse_answer: субъекты фактов со значением A
  при связи R — готовый кирпич, одна точка правды с дорогой
  вопросов по связи); зовать ЦЕЛОЕ мышление нельзя — неподтверждён-
  ная гипотеза обучила бы выслушивание и нейро-модель (петля
  обязана быть гостьей памяти, а не её писателем);
- ПЕТЛЯ: альтернативы перебираются В ПОРЯДКЕ ФРАЗЫ (детерминизм),
  подтверждённые собираются; одна — честный ответ с показом
  проверки, все — все честно, ноль — ветвь МОЛЧИТ (None): фраза
  живёт прежним путём (запасной ответ + слепая зона — материал
  научения не крадётся).

Вид ответа — «петля мысли» (методстат копит её работу отдельно);
причина показывает саму проверку: «проверил жабры — акула,
лёгкие — кот» — человек видит МЫШЛЕНИЕ, а не угадывание. Ярус
честности — 0 (ответ есть точное знание, добытое проверкой
памяти), место в реестре — сразу после «хвостового вопроса»
(свой сегмент спроса о знании, до вычислений).
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import facts, relquestion, relationlisten, roleparse, text
from .state import AppState

# Союз выбора — ВТОРОЕ слово фразы: «кот ИЛИ акула дышит жабрами».
# Один источник правды — roleparse.OR (его читает и шов фантома
# relationlisten.parse_known: субъект со словом «или» — не предмет).
# «или» в значении («жабрами или лёгкими») — хвостовая форма,
# петлей не трогается до этапа 461 (сцена В пробы 459).
OR = roleparse.OR

# Форма вопроса выбора: X или Y + хвост — не меньше 4 слов.
MIN_WORDS = 4

# Форма альтернатив в хвосте: «кто R A или B» — не меньше 4 слов.
ALT_MIN_WORDS = 4


def question(phrase: str) -> Optional[Tuple[str, str, str]]:
    """Вопрос выбора: (X, Y, хвост) / None.

    «кот или акула дышит жабрами» -> («кот», «акула», «дышит
    жабрами»). Форма честна границами: «или» — ВТОРОЕ слово (иначе
    это выбор в значении или середине — чужие обороты); X и Y —
    одиночные слова (многословная сторона — будущие этапы, честно
    молчим); хвост непуст; всего не меньше MIN_WORDS слов.
    Заполнители живой речи («а вот …») срезаются, как у вопросов
    причин (roleparse.FILLERS).
    """
    norm = text.normalize(phrase)
    words = norm.split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if len(words) < MIN_WORDS:
        return None
    if words[1] != OR:
        return None
    x, y = words[0], words[2]
    tail = " ".join(words[3:])
    if not x or not y or x == y or not tail:
        return None
    return x, y, tail


def alternative_shape(phrase: str) -> bool:
    """Форма альтернатив ПО СЛОВАМ (гейт фантома; этап 461).

    True — вопросное слово первое и «или» есть в хвосте: форма
    вопроса альтернатив УЗНАНА независимо от знания (связи могут
    быть пустыми — гейт обязан работать и на пустой памяти, иначе
    вопрос умирает в дороге мнений ДО всякого перебора). Чистый
    предикат: ничего не пишет. Границы те же, что у
    alternative_question, минус знание: убирается только
    различение связи.
    """
    norm = text.normalize(phrase)
    words = norm.split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if len(words) < ALT_MIN_WORDS:
        return False
    if words[0] not in roleparse.QUESTION_WORDS:
        return False
    return OR in words[2:]


def alternative_question(phrase: str,
                         state: AppState) -> Optional[Tuple[str, List[str]]]:
    """Вопрос альтернатив в хвосте: (голова, [альтернативы]) / None.

    «кто дышит жабрами или лёгкими» -> («кто дышит»,
    [«жабрами», «лёгкими»]). Форма честна границами: ПЕРВОЕ слово —
    вопросное (roleparse.QUESTION_WORDS — ни одного нового ключа),
    в остатке есть «или» (граница альтернатив — ПО СЛОВАМ «или»),
    кусков не меньше двух и все непусты; всего не меньше
    ALT_MIN_WORDS слов. Голова — вопросное слово и связь до первой
    альтернативы (граница головы — ПО ЗНАНИЮ, связью из склада).
    «кот или акула дышит жабрами» (форма 459) — вопросным словом
    НЕ начинается: чужая форма, не наша. Заполнители живой речи
    («а вот …») срезаются.
    """
    norm = text.normalize(phrase)
    words = norm.split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    if len(words) < ALT_MIN_WORDS:
        return None
    if words[0] not in roleparse.QUESTION_WORDS:
        return None
    if OR not in words[2:]:
        return None
    # Граница головы — ПО ЗНАНИЮ: связь находится в вопросе тем же
    # кирпичиком, каким её находят вопросы по связи (_relation_in_
    # question: от полной вниз, позиция от начала — детерминизм);
    # голова — вопросное слово + связь, альтернативы — хвост после
    # связи, разделённый «или» («кто дышит» + «жабрами или лёгкими»:
    # «жабрами» — ПЕРВАЯ альтернатива, не часть головы). Связи нет —
    # форма честно молчит (вопрос альтернатив всегда о связи).
    from . import relquestion  # лениво: без цикла импортов

    found = relquestion._relation_in_question(words, state.relations)
    if found is None:
        return None
    relation, size, tail = found
    head = " ".join(words[:1 + words.index(relation[0]) + size - 1])
    alts = _split_alternatives(tail)
    if not head or len(alts) < 2 or any(not alt for alt in alts):
        return None
    return head, alts


def _split_alternatives(words: List[str]) -> List[str]:
    """Куски хвоста между словами «или»: [«жабрами», «лёгкими»].

    «жабрами или лёгкими или плавниками» -> три альтернативы —
    живая речь перечисляет выбор любой длиной. Пустой кусок —
    форма не выстраивается (два «или» подряд), зов caller'а честно
    молчит возвращённым None.
    """
    alts: List[str] = []
    piece: List[str] = []
    for word in words:
        if word == OR:
            alts.append(" ".join(piece))
            piece = []
        else:
            piece.append(word)
    alts.append(" ".join(piece))
    return alts


def _probe(state: AppState, name: str,
           tail: str) -> Optional[str]:
    """ОДИН шаг петли: проверить кандидата чтением знания.

    READ-ONLY (главное правило петли): строится проверочная фраза
    «name tail» и читается знание напрямую — разбор выученной
    связью (relationlisten.parse_known) и прямой поиск факта
    (facts.fact_lookup). Никаких записей: неподтверждённая гипотеза
    не учит никого (возврат — найденное значение или None).

    ЭТАП 460 (гейт субъекта): подтверждение действительно только
    когда субъект найденного знания — РОВНО проверяемая сторона:
    «старый» при факте «старый пембик ест рыбу» — НЕ подтверждение
    «старого» (субъект знания — «старый пембик»): знание усечённой
    стороны — выдумка, петля её не кредитует.
    """
    check = "{} {}".format(name, tail)
    parsed = relationlisten.parse_known(
        check.split(), state.relations)
    if parsed is not None:
        subject, _relation, value = parsed
        if subject == name:
            key = relationlisten.fact_key(*parsed)
            if state.memory.get_fact(key) is not None:
                return value
    found = facts.fact_lookup(check, state)
    if found is not None:
        # Гейт субъекта «это»-факта (тот же род, что у связей):
        # субъект — префикс ключа ДО «это», и он обязан быть РОВНО
        # стороной: «старый пембик это звезда» при проверке «старый»
        # — субъект «старый пембик», усечённая сторона НЕ подтверждена
        # (проверочная фраза совпала с ключом, но субъект знания —
        # другое, более длинное имя).
        from . import triples  # лениво: LINK — единственный источник

        key_norm = text.normalize(found[0])
        cut = key_norm.rsplit(" " + triples.LINK + " ", 1)
        subject = cut[0] if len(cut) == 2 else key_norm
        if text.normalize(subject) == text.normalize(name):
            return found[1]
    return None


def loop(state: AppState, x: str,
         after: List[str]) -> Tuple[Optional[Tuple[str, str, str]],
                                    Optional[Tuple[str, str, str]]]:
    """Рабочая память оборота: подтвердить стороны чтением знания.

    ЭТАП 460 (многословная сторона): слова после «X или» делятся
    на сторону Y и общий хвост СПЛИТАМИ слева направо; граница —
    ПО ЗНАНИЮ: первый сплит, чья сторона подтверждена, задаёт хвост
    (как человек слышит «старый пембик» одним именем). X (первое
    слово фразы) проверяется ХВОСТОМ подтверждённого Y — хвост у
    вопроса один; Y не подтверждён ни на одном сплите — X честно
    проверяется по тем же сплитам (граница по знанию X). Возврат:
    (подтверждение X, подтверждение Y) — каждое (сторона, значение,
    хвост) или None; порядок фразы — детерминизм.
    """
    y_hit = None
    for cut in range(1, len(after)):
        side = " ".join(after[:cut])
        tail = " ".join(after[cut:])
        value = _probe(state, side, tail)
        if value is not None:
            y_hit = (side, value, tail)
            break
    x_hit = None
    if y_hit is not None:
        value = _probe(state, x, y_hit[2])
        if value is not None:
            x_hit = (x, value, y_hit[2])
    else:
        for cut in range(1, len(after)):
            tail = " ".join(after[cut:])
            value = _probe(state, x, tail)
            if value is not None:
                x_hit = (x, value, tail)
                break
    return x_hit, y_hit


def _answer_text(x: str, x_hit, y_hit,
                 after: List[str]) -> Optional[Tuple[str, str, str]]:
    """Текст ответа петли: (текст, причина, уверенность) / None.

    x — имя стороны X (первое слово фразы), x_hit/y_hit — её/его
    подтверждения (сторона, значение, хвост) или None, after —
    слова после «или» (показ неподтверждённого Y без границы).
    None — ни одна сторона не подтверждена (ветвь молчит). Один
    подтверждённый — честный ответ с показом САМОЙ проверки (кто
    проверен и с каким хвостом — человек видит мышление); оба —
    оба честно.
    """
    if x_hit is None and y_hit is None:
        return None
    if x_hit is not None and y_hit is not None:
        return (
            "Проверил обоих по своей памяти: «{} {}» и «{} {}» — "
            "знаю оба. Ответ: оба: {}, {}.".format(
                x_hit[0], x_hit[2], y_hit[0], y_hit[2],
                x_hit[1], y_hit[1]),
            "петля мысли: подтвердились оба — {} и {}".format(
                x_hit[0], y_hit[0]),
            "уверен")
    if x_hit is not None:
        # Подтверждён X: Y показываем всей частью фразы после «или» —
        # его граница по знанию не нашлась, выдумывать её нельзя.
        miss = " ".join(after)
        return (
            "Проверил обоих по своей памяти: «{} {}» — знаю: {}, "
            "«{}» — не нахожу. Ответ: {}.".format(
                x_hit[0], x_hit[2], x_hit[1], miss, x_hit[0]),
            "петля мысли: проверил {} — да, {} — нет".format(
                x_hit[0], after[0]),
            "уверен")
    # Подтверждён Y: X проверен тем же хвостом и не нашёлся.
    return (
        "Проверил обоих по своей памяти: «{} {}» — не нахожу, "
        "«{} {}» — знаю: {}. Ответ: {}.".format(
            x, y_hit[2], y_hit[0], y_hit[2], y_hit[1], y_hit[0]),
        "петля мысли: проверил {} — нет, {} — да".format(
            x, y_hit[0]),
        "уверен")


def _alt_probe(state: AppState, head: str,
               alt: str) -> Optional[List[str]]:
    """ОДИН шаг альтернативной петли: проверить альтернативу чтением.

    READ-ONLY (то же правило, что _probe): для альтернативы строится
    проверочный вопрос «голова + альтернатива» («кто дышит
    жабрами») и ЧИТАЕТСЯ знание напрямую — relquestion._reverse_answer
    (субъекты фактов со значением альтернативы при связи головы;
    готовый кирпич дороги вопросов по связи — одна точка правды,
    никаких новых текстов). Никаких записей: неподтверждённая
    альтернатива никого не учит. Возврат — список субъектов
    (порядок склада) или None.
    """
    check = "{} {}".format(head, alt)
    words = text.normalize(check).split()
    found = relquestion._relation_in_question(words, state.relations)
    if found is None:
        return None
    relation, _size, _tail = found
    answered = relquestion._reverse_answer(alt, relation, state)
    if answered is None:
        return None
    # Субъекты — из причины не вытащишь: пересчитываем ключи памяти
    # тем же правилом, что _reverse_answer (снимок его находок).
    link = " ".join(relation)
    suffix = " " + link + " " + text.normalize(alt)
    names = [key[:len(key) - len(suffix)]
             for key, value in state.memory.items()
             if text.normalize(value) == text.normalize(alt)
             and key.endswith(suffix) and len(key) > len(suffix)]
    return [name for name in names if name]


def alt_loop(state: AppState, head: str,
             alts: List[str]) -> List[Tuple[str, List[str]]]:
    """Рабочая память оборота альтернатив: [(альтернатива, субъекты)].

    Альтернативы перебираются В ПОРЯДКЕ ФРАЗЫ (детерминизм);
    подтверждённые — только они (гипотеза без знания не попадает
    в ответ). Пустой список — ни одна не подтверждена: ветвь
    молчит (caller проверяет).
    """
    hits: List[Tuple[str, List[str]]] = []
    for alt in alts:
        names = _alt_probe(state, head, alt)
        if names:
            hits.append((alt, names))
    return hits


def _alt_answer_text(hits: List[Tuple[str, List[str]]]
                     ) -> Optional[Tuple[str, str, str]]:
    """Текст ответа альтернативной петли: (текст, причина, увер.) / None.

    Пустые hits — None (ветвь молчит). Ответ показывает САМУ
    проверку: каждая альтернатива — с кем нашлась («проверил жабры —
    акула, лёгкие — кот»), неподтверждённая — честным «не нахожу».
    """
    if not hits:
        return None
    shown = "; ".join("{} — {}".format(alt, ", ".join(
        "«{}»".format(name) for name in names))
        for alt, names in hits)
    reason = "петля мысли: проверил {}; {}".format(
        ", ".join(alt for alt, _names in hits),
        "подтвердились " + ", ".join(
            "{} ({})".format(alt, ", ".join(names))
            for alt, names in hits))
    return ("Проверил каждую по своей памяти: {} — вот что знаю: "
            "{}.".format(
                ", ".join(alt for alt, _names in hits), shown),
            reason,
            "уверен")


def reply(phrase: str,
          state: AppState) -> Optional[Tuple[str, str, str, str]]:
    """Ветвь «петля мысли»: (ответ, причина, уверенность, вид) / None.

    None — фраза не вопрос выбора ИЛИ ни один кандидат не
    подтвердился: фраза живёт прежним путём мышления (запасной
    ответ + слепая зона — материал научения не крадётся петлёй).
    ЭТАП 461: вторая форма — альтернативы в хвосте («кто дышит
    жабрами или лёгкими»): петля проверяет КАЖДУЮ альтернативу
    чтением знания и отвечает подтверждёнными.
    """
    asked = question(phrase)
    if asked is None:
        alt = alternative_question(phrase, state)
        if alt is None:
            return None
        head, alts = alt
        hits = alt_loop(state, head, alts)
        built = _alt_answer_text(hits)
        if built is None:
            return None
        answer, reason, confidence = built
        return answer, reason, confidence, "петля мысли"
    x = asked[0]
    from . import roleparse  # лениво: тот же источник, что question

    words = text.normalize(phrase).split()
    while words and words[0] in roleparse.FILLERS:
        words = words[1:]
    after = words[2:]
    if not after:
        return None
    x_hit, y_hit = loop(state, x, after)
    built = _answer_text(x, x_hit, y_hit, after)
    if built is None:
        return None
    answer, reason, confidence = built
    return answer, reason, confidence, "петля мысли"
