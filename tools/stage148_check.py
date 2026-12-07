# -*- coding: utf-8 -*-
"""Проверки этапа 148 (петля R20 — шаг 6: первый оборот по указателю).

Указатель петли живого роста (slowmap.pointer, этап 147) назвал ветвь
«мышление» — профиль внутри неё нашёл виновника: в match_modules /
match_bricks карты кода корень СЛОВА ВОПРОСА пересчитывался внутри
цикла по карточкам — 218 карточек × каждое слово = 44 тыс. вызовов
root на живом круге. Правка (прецедент — чистая функция → вынос/кэш
этапов 132/136/146): topic_stems считает корни ОДИН РАЗ на вопрос.

Честный урок этапа (главное его открытие): cProfile завышает
вызов-тяжёлый код в ~5 раз (0.82 с под профилировщиком против
0.168 с без него на том же круге) — первое «ускорение ×2.9»
оказалось артефактом сравнения профиль-против-живого. Правильный
замер — только одним способом; победа правки честная, но скромная:
44 тыс. вызовов корня → по числу слов на вопрос, живой круг
0.168 → 0.161 с (лучший из 3), 100 прогретых вопросов о коде
0.621 → 0.613 с. Настоящий следующий шаг (материал записан
в планах) — инвертированный индекс корней → карточки: подбор
без полного прохода по 218 карточкам.

Что проверяется (быстро, без долгих прогонов — потолок сессии):

1. ЭКВИВАЛЕНТНОСТЬ: новая выборка равна прежней логике дословно —
   наивная реализация (корень внутри цикла, прежний порядок) против
   новой (topic_stems до циклов) на настоящей карте кода: модули
   и кирпичики совпадают списками на десятках тем, включая пустую,
   чужую и многословную;
2. ОДИН РАЗ: корни вопроса считаются раз на вопрос — число вызовов
   root при подборе равно числу слов темы (прежде — карточки ×
   слова) — детерминированное доказательство правки;
3. НЕ МЕДЛЕННЕЕ: время — только страховка от регресса (щедрый
   потолок ×1.2), не источник победных чисел (урок честного замера);
4. ЖИВАЯ ПРОГРАММА: вопросы о коде отвечают носителями по карте,
   повтор — дословно (вынос корней не меняет поведение).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import time

from checklib import expect, repl_turn, run_program


def _naive_modules(topic_words, cards, root, same_root, min_stem,
                  normalize):
    """Прежняя логика match_modules: корень слова внутри цикла карточек.

    Дословно прежний код (этап 146): старый формат карточек тоже
    поддержан — сравнение честно на любом входе.
    """
    found = []
    for card in cards:
        if len(card) == 4:
            name, clean_title, header_roots = card[0], card[1], card[2]
        else:
            name, title = card[0], card[1]
            clean_title = title.split("(")[0].strip()
            stem_source = normalize(
                name.replace("/", " ").replace(".", " ")
                + " " + clean_title)
            header_roots = [root(one) for one in stem_source.split()]
        for word in topic_words:
            stem = root(word)
            if len(stem) < min_stem:
                continue
            if any(same_root(stem, one) for one in header_roots):
                found.append(name if not clean_title
                             else "{} — {}".format(name, clean_title))
                break
    return found


def _naive_bricks(topic_words, cards, root, same_root, min_stem,
                  shown):
    """Прежняя логика match_bricks: корень слова внутри цикла строк.

    Дословно прежний код (этап 146) для разобранных карточек
    cached_cards (4-формат — живой путь вопросов о коде).
    """
    lines = []
    for card in cards:
        for element, function, row_stems in card[3]:
            for word in topic_words:
                stem = root(word)
                if len(stem) < min_stem:
                    continue
                if any(same_root(stem, one) for one in row_stems):
                    lines.append("{} — {}".format(element, function))
                    break
            if len(lines) >= shown:
                break
        if len(lines) >= shown:
            break
    return lines


def check_equivalence() -> None:
    """Эквивалентность: новая выборка равна прежней логике дословно."""
    from agi.core import codemap, morph, text
    from agi.core.state import AppState

    state = AppState(ram=True)
    source = codemap.map_text(state)
    cards = codemap.cached_cards(source, wanted=False)
    py_cards = [card for card in cards if ".py" in card[0]]
    ok = len(py_cards) > 100  # настоящая карта, не огрызок
    topics = [
        ["мнения"], ["факты"], ["памяти"], ["мыслишь", "думает"],
        ["звуки"], ["картинки"], ["числа"], ["игра"], ["файлы"],
        ["структура"], ["модуль", "мышления"], ["кит"], ["а"],
        [], ["чем", "ты", "слышишь", "мнения"],
    ]
    for words in topics:
        new_m = codemap.match_modules(words, py_cards)
        old_m = _naive_modules(words, py_cards, codemap.root,
                               codemap.same_root, morph.MIN_STEM,
                               text.normalize)
        if new_m != old_m:
            ok = False
            break
        new_b = codemap.match_bricks(words, py_cards)
        old_b = _naive_bricks(words, py_cards, codemap.root,
                              codemap.same_root, morph.MIN_STEM,
                              codemap.SHOWN_BRICKS)
        if new_b != old_b:
            ok = False
            break
    # Нормализация темы — тот же результат: корни считаются
    # от нормализованных слов, как прежде (text.normalize снаружи
    # не менялся, порядок тот же).
    ok = ok and codemap.match_modules(
        [text.normalize(one) for one in ["память", "модули"]], py_cards) \
        == _naive_modules([text.normalize(one) for one in ["память",
                                                            "модули"]],
                          py_cards, codemap.root, codemap.same_root,
                          morph.MIN_STEM, text.normalize)
    expect("обороты по указателю: выборка эквивалентна дословно", ok,
           "{} тем, {} карточек".format(len(topics), len(py_cards)))


def check_once_per_question() -> None:
    """Корни вопроса — раз на вопрос: root зовётся по числу слов."""
    from agi.core import codemap
    from agi.core.state import AppState

    state = AppState(ram=True)
    source = codemap.map_text(state)
    cards = [card for card in codemap.cached_cards(source, wanted=False)
             if ".py" in card[0]]
    calls = [0]
    real_root = codemap.root

    def counted(word):
        calls[0] += 1
        return real_root(word)

    codemap.root = counted  # счётчик вызовов на живом кирпичике
    try:
        codemap.match_modules(["мнения", "факты", "памяти"], cards)
        modules_calls = calls[0]
        codemap.match_bricks(["мнения", "факты", "памяти"], cards)
        bricks_calls = calls[0] - modules_calls
    finally:
        codemap.root = real_root  # кирпичик возвращён, что бы ни было
    ok = modules_calls == 3  # ровно по числу слов, не карточки × слова
    ok = ok and bricks_calls == 3
    expect("обороты по указателю: корни — раз на вопрос", ok,
           "модули: {} вызова, кирпичики: {} (карточек {})".format(
               modules_calls, bricks_calls, len(cards)))


def check_faster() -> None:
    """Замер честен: не медленнее прежней; главный итог — в вызовах.

    Честный урок этапа: сравнение «до/после» только ОДНИМ способом —
    cProfile завышает вызов-тяжёлый код (×4.9 на этом материале:
    0.82 с под профилировщиком против 0.168 с без него). Поэтому
    доказательство правки здесь — детерминированное число вызовов
    (check_once_per_question), а время — только страховка от
    регресса (щедрый потолок ×1.2), не источник победных чисел.
    """
    from agi.core import codemap, morph, text
    from agi.core.state import AppState

    state = AppState(ram=True)
    source = codemap.map_text(state)
    cards = [card for card in codemap.cached_cards(source, wanted=False)
             if ".py" in card[0]]
    # Темы — как настоящие вопросы (многословные): именно на них
    # прежде корень считался на каждую карточку × слово.
    topics = [["прибор", "для", "определения", "направления",
               "ветра"],
              ["мыслишь", "и", "ищешь", "факты", "о", "столицах"],
              ["модуль", "памяти", "и", "мышления", "системы"],
              ["как", "ты", "слышишь", "мнения", "и", "звуки"],
              ["видишь", "картинки", "и", "читаешь", "файлы"],
              ["считаешь", "числа", "и", "играешь", "в", "игры"],
              ["структура", "кода", "и", "носители", "умений"],
              ["учишься", "новому", "и", "запоминаешь", "факты"]]

    def run_new():
        for words in topics:
            codemap.match_modules(words, cards)
            codemap.match_bricks(words, cards)

    def run_old():
        for words in topics:
            _naive_modules(words, cards, codemap.root,
                           codemap.same_root, morph.MIN_STEM,
                           text.normalize)
            _naive_bricks(words, cards, codemap.root, codemap.same_root,
                          morph.MIN_STEM, codemap.SHOWN_BRICKS)

    run_new()  # прогрев: морфология и карта уже в кэше — честно
    run_old()
    start = time.monotonic()
    run_new()
    new = time.monotonic() - start
    start = time.monotonic()
    run_old()
    old = time.monotonic() - start
    ok = new <= old * 1.2  # не медленнее прежней (щедрый потолок)
    expect("обороты по указателю: замер честен, не медленнее", ok,
           "новая {:.0f} мс против прежней {:.0f} мс; победа этапа — "
           "в вызовах корня, не в секундах".format(new * 1000,
                                                    old * 1000))


def check_live_program() -> None:
    """Живая программа: носители по карте, повтор — дословно."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    questions = ("чем ты слышишь мнения", "как ты ищешь факты",
                 "какой у тебя модуль памяти",
                 "что изменится если убрать модуль memory")
    first = [repl_turn(question, state) for question in questions]
    # Три формы ответа о коде (как в этапе 146): носитель умения,
    # структура («модул») и прогноз по связям.
    ok = all("носитель в моём коде" in one or "модул" in one
             or "Прогноз" in one for one in first)
    second = [repl_turn(question, state) for question in questions]
    ok = ok and first == second  # вынос корней не меняет поведение
    done = run_program("чем ты слышишь мнения\n"
                       "как быстро ты самоулучшаешься\n"
                       "выход\n")
    ok = ok and done.returncode == 0
    ok = ok and "носитель в моём коде" in done.stdout
    ok = ok and "петля указала сама" in done.stdout  # указатель жив
    expect("обороты по указателю: живая программа прежним ответом", ok,
           "")


def run_all() -> None:
    """Открывает проверки этапа 148 одной функцией (прецедент — этапы)."""
    check_equivalence()
    check_once_per_question()
    check_faster()
    check_live_program()
